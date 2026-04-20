#!/bin/bash
set -euo pipefail

mkdir -p /app/src /app/bin /app/output

cat > /app/src/go.mod <<'EOF'
module btinspect

go 1.23
EOF

cat > /app/src/main.go <<'GOEOF'
package main

import (
	"bytes"
	"crypto/sha1"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"hash/crc32"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

type P struct {
	b []byte
	i int
}

type OD struct {
	K []string
	V []interface{}
	R [][2]int
}

func (d *OD) Get(k string) interface{} {
	for i, kk := range d.K {
		if kk == k {
			return d.V[i]
		}
	}
	return nil
}

func (d *OD) Range(k string) [2]int {
	for i, kk := range d.K {
		if kk == k {
			return d.R[i]
		}
	}
	return [2]int{-1, -1}
}

func (p *P) parse() interface{} {
	if p.i >= len(p.b) {
		panic("eof")
	}
	c := p.b[p.i]
	switch {
	case c == 'i':
		p.i++
		j := p.i
		for p.b[j] != 'e' {
			j++
		}
		n, err := strconv.ParseInt(string(p.b[p.i:j]), 10, 64)
		if err != nil {
			panic(err)
		}
		p.i = j + 1
		return n
	case c >= '0' && c <= '9':
		j := p.i
		for p.b[j] != ':' {
			j++
		}
		L, err := strconv.Atoi(string(p.b[p.i:j]))
		if err != nil {
			panic(err)
		}
		start := j + 1
		end := start + L
		p.i = end
		return p.b[start:end]
	case c == 'l':
		p.i++
		var out []interface{}
		for p.b[p.i] != 'e' {
			out = append(out, p.parse())
		}
		p.i++
		return out
	case c == 'd':
		p.i++
		d := &OD{}
		for p.b[p.i] != 'e' {
			kRaw := p.parse()
			k := string(kRaw.([]byte))
			vs := p.i
			v := p.parse()
			ve := p.i
			d.K = append(d.K, k)
			d.V = append(d.V, v)
			d.R = append(d.R, [2]int{vs, ve})
		}
		p.i++
		return d
	}
	panic(fmt.Sprintf("bad char %c at %d", c, p.i))
}

func toI(v interface{}) int64      { return v.(int64) }
func toS(v interface{}) string     { return string(v.([]byte)) }
func toBytes(v interface{}) []byte { return v.([]byte) }

func writeJSON(path string, v interface{}) error {
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()
	enc := json.NewEncoder(f)
	enc.SetIndent("", "  ")
	enc.SetEscapeHTML(false)
	return enc.Encode(v)
}

func pct(s string) string {
	var sb strings.Builder
	for i := 0; i < len(s); i++ {
		c := s[i]
		unreserved := (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.' || c == '~'
		if unreserved {
			sb.WriteByte(c)
		} else {
			sb.WriteString(fmt.Sprintf("%%%02X", c))
		}
	}
	return sb.String()
}

type FileRec struct {
	Length int64
	Path   []string
	IsPad  bool
}

type FileEntry struct {
	Path   string `json:"path"`
	Length int64  `json:"length"`
}

type InfoOut struct {
	Name        string      `json:"name"`
	PieceLength int64       `json:"piece_length"`
	TotalLength int64       `json:"total_length"`
	NumPieces   int         `json:"num_pieces"`
	NumFiles    int         `json:"num_files"`
	InfoHash    string      `json:"info_hash"`
	Trackers    []string    `json:"trackers"`
	Files       []FileEntry `json:"files"`
}

type PieceOut struct {
	Index    int    `json:"index"`
	Length   int    `json:"length"`
	Expected string `json:"expected"`
	Actual   string `json:"actual"`
	OK       bool   `json:"ok"`
}

type TreeOut struct {
	Root   string `json:"root"`
	Leaves int    `json:"leaves"`
	Levels int    `json:"levels"`
}

func die(msg string) {
	fmt.Fprintln(os.Stderr, msg)
	os.Exit(1)
}

func parseFiles(info *OD) []FileRec {
	raw := info.Get("files").([]interface{})
	out := make([]FileRec, 0, len(raw))
	for _, fe := range raw {
		d := fe.(*OD)
		L := toI(d.Get("length"))
		pathList := d.Get("path").([]interface{})
		comps := make([]string, 0, len(pathList))
		for _, c := range pathList {
			comps = append(comps, toS(c))
		}
		out = append(out, FileRec{Length: L, Path: comps, IsPad: len(comps) > 0 && comps[0] == ".pad"})
	}
	return out
}

func extractTrackers(root *OD) []string {
	var out []string
	seen := map[string]bool{}
	add := func(s string) {
		if !seen[s] {
			seen[s] = true
			out = append(out, s)
		}
	}
	if al := root.Get("announce-list"); al != nil {
		for _, tier := range al.([]interface{}) {
			for _, u := range tier.([]interface{}) {
				add(toS(u))
			}
		}
	} else if a := root.Get("announce"); a != nil {
		add(toS(a))
	}
	return out
}

func merkleTree(pieces []byte) (string, int, int) {
	var leaves [][]byte
	for i := 0; i < len(pieces); i += 20 {
		leaf := make([]byte, 20)
		copy(leaf, pieces[i:i+20])
		leaves = append(leaves, leaf)
	}
	nOrig := len(leaves)
	pow := 1
	for pow < nOrig {
		pow <<= 1
	}
	for len(leaves) < pow {
		last := make([]byte, 20)
		copy(last, leaves[len(leaves)-1])
		leaves = append(leaves, last)
	}
	levels := 1
	for len(leaves) > 1 {
		next := make([][]byte, 0, len(leaves)/2)
		for i := 0; i < len(leaves); i += 2 {
			combined := make([]byte, 0, 40)
			combined = append(combined, leaves[i]...)
			combined = append(combined, leaves[i+1]...)
			h := sha1.Sum(combined)
			b := make([]byte, 20)
			copy(b, h[:])
			next = append(next, b)
		}
		leaves = next
		levels++
	}
	return hex.EncodeToString(leaves[0]), nOrig, levels
}

func readAllFiles(files []FileRec) []byte {
	var buf []byte
	for _, f := range files {
		b, err := os.ReadFile(filepath.Join(append([]string{"/app/data/files"}, f.Path...)...))
		if err != nil {
			die(err.Error())
		}
		buf = append(buf, b...)
	}
	return buf
}

func readLogicalPayload(files []FileRec) []byte {
	var buf []byte
	for _, f := range files {
		if f.IsPad {
			continue
		}
		b, err := os.ReadFile(filepath.Join(append([]string{"/app/data/files"}, f.Path...)...))
		if err != nil {
			die(err.Error())
		}
		buf = append(buf, b...)
	}
	return buf
}

func parseNonNegInt(s string) (int, bool) {
	if s == "" {
		return 0, false
	}
	for _, c := range s {
		if c < '0' || c > '9' {
			return 0, false
		}
	}
	n, err := strconv.Atoi(s)
	if err != nil || n < 0 {
		return 0, false
	}
	return n, true
}

func main() {
	if len(os.Args) < 2 {
		die("usage: btinspect <info|pieces|magnet|tree|extract|filemap|compact>")
	}
	data, err := os.ReadFile("/app/data/sample.torrent")
	if err != nil {
		die(err.Error())
	}
	p := &P{b: data}
	root := p.parse().(*OD)
	info := root.Get("info").(*OD)
	infoRange := root.Range("info")
	infoBytes := data[infoRange[0]:infoRange[1]]
	sum := sha1.Sum(infoBytes)
	infoHash := hex.EncodeToString(sum[:])

	name := toS(info.Get("name"))
	pieceLen := toI(info.Get("piece length"))
	piecesBytes := toBytes(info.Get("pieces"))
	numPieces := len(piecesBytes) / 20
	allFiles := parseFiles(info)
	trackers := extractTrackers(root)

	var totalLogical int64
	var visible []FileEntry
	for _, f := range allFiles {
		if f.IsPad {
			continue
		}
		totalLogical += f.Length
		visible = append(visible, FileEntry{Path: strings.Join(f.Path, "/"), Length: f.Length})
	}

	switch os.Args[1] {
	case "info":
		if len(os.Args) != 2 {
			die("info takes no arguments")
		}
		out := InfoOut{
			Name:        name,
			PieceLength: pieceLen,
			TotalLength: totalLogical,
			NumPieces:   numPieces,
			NumFiles:    len(visible),
			InfoHash:    infoHash,
			Trackers:    trackers,
			Files:       visible,
		}
		if out.Trackers == nil {
			out.Trackers = []string{}
		}
		if err := writeJSON("/app/output/info.json", out); err != nil {
			die(err.Error())
		}
	case "pieces":
		if len(os.Args) != 2 {
			die("pieces takes no arguments")
		}
		all := readAllFiles(allFiles)
		out := make([]PieceOut, 0, numPieces)
		for i := 0; i < numPieces; i++ {
			start := i * int(pieceLen)
			end := start + int(pieceLen)
			if end > len(all) {
				end = len(all)
			}
			if start > len(all) {
				start = len(all)
			}
			slice := all[start:end]
			h := sha1.Sum(slice)
			act := hex.EncodeToString(h[:])
			exp := hex.EncodeToString(piecesBytes[i*20 : i*20+20])
			out = append(out, PieceOut{Index: i, Length: len(slice), Expected: exp, Actual: act, OK: act == exp})
		}
		if err := writeJSON("/app/output/pieces.json", out); err != nil {
			die(err.Error())
		}
	case "magnet":
		if len(os.Args) != 2 {
			die("magnet takes no arguments")
		}
		line := fmt.Sprintf("magnet:?xt=urn:btih:%s&dn=%s&xl=%d", infoHash, pct(name), totalLogical)
		for _, tr := range trackers {
			line += "&tr=" + pct(tr)
		}
		if err := os.WriteFile("/app/output/magnet.txt", []byte(line), 0o644); err != nil {
			die(err.Error())
		}
	case "tree":
		if len(os.Args) != 2 {
			die("tree takes no arguments")
		}
		root, leaves, levels := merkleTree(piecesBytes)
		if err := writeJSON("/app/output/tree.json", TreeOut{Root: root, Leaves: leaves, Levels: levels}); err != nil {
			die(err.Error())
		}
	case "filemap":
		if len(os.Args) != 2 {
			die("filemap takes no arguments")
		}
		type SegOut struct {
			Path    string `json:"path"`
			FileOff int    `json:"file_offset"`
			Len     int    `json:"length"`
			Padding bool   `json:"padding"`
		}
		type MapOut struct {
			Index    int      `json:"index"`
			Length   int      `json:"length"`
			Segments []SegOut `json:"segments"`
		}
		streamLen := 0
		for _, f := range allFiles {
			streamLen += int(f.Length)
		}
		var fmap []MapOut
		for pi := 0; pi < numPieces; pi++ {
			pStart := pi * int(pieceLen)
			pEnd := pStart + int(pieceLen)
			if pEnd > streamLen {
				pEnd = streamLen
			}
			pm := MapOut{Index: pi, Length: pEnd - pStart}
			fOff := 0
			for _, f := range allFiles {
				fEnd := fOff + int(f.Length)
				oStart := max(pStart, fOff)
				oEnd := min(pEnd, fEnd)
				if oStart < oEnd {
					pm.Segments = append(pm.Segments, SegOut{
						Path:    strings.Join(f.Path, "/"),
						FileOff: oStart - fOff,
						Len:     oEnd - oStart,
						Padding: f.IsPad,
					})
				}
				fOff = fEnd
			}
			fmap = append(fmap, pm)
		}
		if err := writeJSON("/app/output/filemap.json", fmap); err != nil {
			die(err.Error())
		}
	case "extract":
		if len(os.Args) != 4 {
			die("usage: extract <start> <length>")
		}
		start, ok1 := parseNonNegInt(os.Args[2])
		length, ok2 := parseNonNegInt(os.Args[3])
		if !ok1 || !ok2 {
			die("start and length must be non negative integers")
		}
		logical := readLogicalPayload(allFiles)
		if start+length > len(logical) {
			die("slice exceeds logical payload")
		}
		outPath := fmt.Sprintf("/app/output/slice_%d_%d.bin", start, length)
		if err := os.WriteFile(outPath, logical[start:start+length], 0o644); err != nil {
			die(err.Error())
		}
	case "compact":
		if len(os.Args) != 2 {
			die("compact takes no arguments")
		}
		allStream := readAllFiles(allFiles)
		bf := make([]byte, (numPieces+7)/8)
		allOK := true
		for i := 0; i < numPieces; i++ {
			start := i * int(pieceLen)
			end := start + int(pieceLen)
			if end > len(allStream) {
				end = len(allStream)
			}
			chunk := allStream[start:end]
			h := sha1.Sum(chunk)
			if bytes.Equal(h[:], piecesBytes[i*20:(i+1)*20]) {
				bf[i/8] |= 1 << uint(7-i%8)
			} else {
				allOK = false
			}
		}
		hasPad := false
		for _, f := range allFiles {
			if f.IsPad {
				hasPad = true
				break
			}
		}
		var flags byte
		if allOK {
			flags |= 0x80
		}
		if hasPad {
			flags |= 0x40
		}
		preamble := []byte{0x42, 0x54, 0x01, flags}
		var filesBuf []byte
		for _, f := range allFiles {
			if f.IsPad {
				continue
			}
			pathStr := strings.Join(f.Path, "/")
			pathBytes := []byte(pathStr)
			entry := make([]byte, 4+2+len(pathBytes))
			binary.BigEndian.PutUint32(entry[0:4], uint32(f.Length))
			binary.BigEndian.PutUint16(entry[4:6], uint16(len(pathBytes)))
			copy(entry[6:], pathBytes)
			filesBuf = append(filesBuf, entry...)
		}
		mRoot, _, _ := merkleTree(piecesBytes)
		rootBytes, _ := hex.DecodeString(mRoot)
		header := make([]byte, 32)
		copy(header[0:20], sum[:])
		binary.BigEndian.PutUint32(header[20:24], uint32(totalLogical))
		binary.BigEndian.PutUint32(header[24:28], uint32(pieceLen))
		binary.BigEndian.PutUint16(header[28:30], uint16(numPieces))
		binary.BigEndian.PutUint16(header[30:32], uint16(len(visible)))
		var compactOut []byte
		compactOut = append(compactOut, preamble...)
		compactOut = append(compactOut, header...)
		compactOut = append(compactOut, bf...)
		compactOut = append(compactOut, filesBuf...)
		compactOut = append(compactOut, rootBytes...)
		if err := os.WriteFile("/app/output/compact.bin", compactOut, 0o644); err != nil {
			die(err.Error())
		}
	case "summary":
		if len(os.Args) != 2 {
			die("summary takes no arguments")
		}
		crc := crc32.ChecksumIEEE(infoBytes)
		var totalPad int64
		for _, f := range allFiles {
			if f.IsPad {
				totalPad += f.Length
			}
		}
		streamLen := 0
		for _, f := range allFiles {
			streamLen += int(f.Length)
		}
		var crossings int
		for pi := 0; pi < numPieces; pi++ {
			pStart := pi * int(pieceLen)
			pEnd := pStart + int(pieceLen)
			if pEnd > streamLen {
				pEnd = streamLen
			}
			fOff := 0
			fc := 0
			for _, f := range allFiles {
				fEnd := fOff + int(f.Length)
				oS := max(pStart, fOff)
				oE := min(pEnd, fEnd)
				if oS < oE {
					fc++
				}
				fOff = fEnd
			}
			if fc > 1 {
				crossings++
			}
		}
		var tierCount int
		if al := root.Get("announce-list"); al != nil {
			tierCount = len(al.([]interface{}))
		}
		mRoot2, _, _ := merkleTree(piecesBytes)
		merkleRaw, _ := hex.DecodeString(mRoot2)
		chainIn := make([]byte, 0, 40)
		chainIn = append(chainIn, merkleRaw...)
		chainIn = append(chainIn, sum[:]...)
		chainHash := sha1.Sum(chainIn)
		sOut := make([]byte, 35)
		sOut[0] = 0x42
		sOut[1] = 0x54
		sOut[2] = 0x53
		sOut[3] = 0x4D
		binary.BigEndian.PutUint32(sOut[4:8], crc)
		binary.BigEndian.PutUint32(sOut[8:12], uint32(totalPad))
		binary.BigEndian.PutUint16(sOut[12:14], uint16(crossings))
		sOut[14] = byte(tierCount)
		copy(sOut[15:35], chainHash[:])
		if err := os.WriteFile("/app/output/summary.bin", sOut, 0o644); err != nil {
			die(err.Error())
		}
	default:
		die("unknown subcommand")
	}
}
GOEOF

cd /app/src
go build -o /app/bin/btinspect .

/app/bin/btinspect info
/app/bin/btinspect pieces
/app/bin/btinspect magnet
/app/bin/btinspect tree
/app/bin/btinspect filemap
/app/bin/btinspect compact
/app/bin/btinspect summary
/app/bin/btinspect extract 80 45
