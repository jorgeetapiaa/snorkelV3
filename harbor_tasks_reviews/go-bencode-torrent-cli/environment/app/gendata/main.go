package main

import (
	"crypto/sha1"
	"os"
	"path/filepath"
	"strconv"
)

func bStr(s []byte) []byte {
	out := []byte(strconv.Itoa(len(s)))
	out = append(out, ':')
	out = append(out, s...)
	return out
}

func bInt(n int64) []byte {
	return []byte("i" + strconv.FormatInt(n, 10) + "e")
}

func bKey(k string) []byte { return bStr([]byte(k)) }

func makeFile(length int, path []string) []byte {
	var out []byte
	out = append(out, 'd')
	out = append(out, bKey("length")...)
	out = append(out, bInt(int64(length))...)
	out = append(out, bKey("path")...)
	out = append(out, 'l')
	for _, comp := range path {
		out = append(out, bStr([]byte(comp))...)
	}
	out = append(out, 'e')
	out = append(out, 'e')
	return out
}

func main() {
	dataDir := "/app/data"
	filesDir := filepath.Join(dataDir, "files")
	if err := os.MkdirAll(filepath.Join(filesDir, ".pad"), 0o755); err != nil {
		panic(err)
	}

	aBase := []byte("abcdefghij")
	var a []byte
	for i := 0; i < 8; i++ {
		a = append(a, aBase...)
	}

	bBase := []byte("ABCDE")
	var b []byte
	for i := 0; i < 9; i++ {
		b = append(b, bBase...)
	}

	cBase := []byte("0123456789")
	var c []byte
	for i := 0; i < 20; i++ {
		c = append(c, cBase...)
	}

	pad1 := make([]byte, 20)
	pad2 := make([]byte, 15)

	write := func(p string, data []byte) {
		if err := os.WriteFile(p, data, 0o644); err != nil {
			panic(err)
		}
	}
	write(filepath.Join(filesDir, "a.txt"), a)
	write(filepath.Join(filesDir, "b.txt"), b)
	write(filepath.Join(filesDir, "c.txt"), c)
	write(filepath.Join(filesDir, ".pad", "20"), pad1)
	write(filepath.Join(filesDir, ".pad", "15"), pad2)

	pieceLen := 64
	var all []byte
	all = append(all, a...)
	all = append(all, pad1...)
	all = append(all, b...)
	all = append(all, pad2...)
	all = append(all, c...)

	var pieces []byte
	for i := 0; i < len(all); i += pieceLen {
		end := i + pieceLen
		if end > len(all) {
			end = len(all)
		}
		h := sha1.Sum(all[i:end])
		pieces = append(pieces, h[:]...)
	}

	name := []byte("Sample Corpus \xe2\x84\xa2")

	filesList := []byte{'l'}
	filesList = append(filesList, makeFile(len(a), []string{"a.txt"})...)
	filesList = append(filesList, makeFile(20, []string{".pad", "20"})...)
	filesList = append(filesList, makeFile(len(b), []string{"b.txt"})...)
	filesList = append(filesList, makeFile(15, []string{".pad", "15"})...)
	filesList = append(filesList, makeFile(len(c), []string{"c.txt"})...)
	filesList = append(filesList, 'e')

	var info []byte
	info = append(info, 'd')
	info = append(info, bKey("pieces")...)
	info = append(info, bStr(pieces)...)
	info = append(info, bKey("piece length")...)
	info = append(info, bInt(int64(pieceLen))...)
	info = append(info, bKey("name")...)
	info = append(info, bStr(name)...)
	info = append(info, bKey("files")...)
	info = append(info, filesList...)
	info = append(info, 'e')

	var torrent []byte
	torrent = append(torrent, 'd')
	torrent = append(torrent, bKey("announce")...)
	torrent = append(torrent, bStr([]byte("http://tracker.example.com/announce"))...)
	torrent = append(torrent, bKey("announce-list")...)
	torrent = append(torrent, 'l')
	torrent = append(torrent, 'l')
	torrent = append(torrent, bStr([]byte("http://primary.example.com/announce"))...)
	torrent = append(torrent, 'e')
	torrent = append(torrent, 'l')
	torrent = append(torrent, bStr([]byte("udp://backup.example:6969"))...)
	torrent = append(torrent, bStr([]byte("http://primary.example.com/announce"))...)
	torrent = append(torrent, bStr([]byte("http://backup2.example/ann"))...)
	torrent = append(torrent, 'e')
	torrent = append(torrent, 'e')
	torrent = append(torrent, bKey("info")...)
	torrent = append(torrent, info...)
	torrent = append(torrent, 'e')

	write(filepath.Join(dataDir, "sample.torrent"), torrent)
}
