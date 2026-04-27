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

func makePattern(base []byte, length int) []byte {
	out := make([]byte, length)
	for i := range out {
		out[i] = base[i%len(base)]
	}
	return out
}

func main() {
	dataDir := "/app/data"
	filesDir := filepath.Join(dataDir, "files")
	for _, d := range []string{
		filepath.Join(filesDir, "sub1"),
		filepath.Join(filesDir, "sub2"),
		filepath.Join(filesDir, ".pad"),
	} {
		if err := os.MkdirAll(d, 0o755); err != nil {
			panic(err)
		}
	}

	// Physical stream layout (piece length = 64):
	//   sub1/alpha.dat : 193 bytes  (phys   0 – 192)
	//   .pad/63        :  63 bytes  (phys 193 – 255)  → 4 complete pieces
	//   sub1/beta.dat  : 257 bytes  (phys 256 – 512)
	//   .pad/31        :  31 bytes  (phys 513 – 543)  → 8.5 pieces
	//   sub2/gamma.dat : 128 bytes  (phys 544 – 671)  → 10.5 pieces
	//   sub2/delta.dat : 160 bytes  (phys 672 – 831)  → 13 pieces
	//   .pad/96        :  96 bytes  (phys 832 – 927)
	//   epsilon.dat    : 224 bytes  (phys 928 – 1151) → 18 pieces
	//   zeta.dat       : 144 bytes  (phys 1152 – 1295)
	//   .pad/10        :  10 bytes  (phys 1296 – 1305) → 21 pieces (last partial: 26B)

	alpha := makePattern([]byte("abcdefghijklmnopqrst"), 193)
	beta := makePattern([]byte("ABCDEFGHIJKLMNOPQRST"), 257)
	gamma := makePattern([]byte("01234567890123456789"), 128)
	delta := makePattern([]byte("!\"#$%&'()*+,-./0123"), 160)
	epsilon := makePattern([]byte("ghijklmnopqrstuvwxyz"), 224)
	zeta := makePattern([]byte("ZYXWVUTSRQPONMLKJIHG"), 144)

	pad63 := make([]byte, 63)
	pad31 := make([]byte, 31)
	pad96 := make([]byte, 96)
	pad48 := make([]byte, 10)

	write := func(p string, data []byte) {
		if err := os.WriteFile(p, data, 0o644); err != nil {
			panic(err)
		}
	}
	write(filepath.Join(filesDir, "sub1", "alpha.dat"), alpha)
	write(filepath.Join(filesDir, "sub1", "beta.dat"), beta)
	write(filepath.Join(filesDir, "sub2", "gamma.dat"), gamma)
	write(filepath.Join(filesDir, "sub2", "delta.dat"), delta)
	write(filepath.Join(filesDir, "epsilon.dat"), epsilon)
	write(filepath.Join(filesDir, "zeta.dat"), zeta)
	write(filepath.Join(filesDir, ".pad", "63"), pad63)
	write(filepath.Join(filesDir, ".pad", "31"), pad31)
	write(filepath.Join(filesDir, ".pad", "96"), pad96)
	write(filepath.Join(filesDir, ".pad", "10"), pad48)

	pieceLen := 64
	var all []byte
	all = append(all, alpha...)
	all = append(all, pad63...)
	all = append(all, beta...)
	all = append(all, pad31...)
	all = append(all, gamma...)
	all = append(all, delta...)
	all = append(all, pad96...)
	all = append(all, epsilon...)
	all = append(all, zeta...)
	all = append(all, pad48...) // 10 bytes, makes last piece partial (26 bytes)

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
	filesList = append(filesList, makeFile(len(alpha), []string{"sub1", "alpha.dat"})...)
	filesList = append(filesList, makeFile(63, []string{".pad", "63"})...)
	filesList = append(filesList, makeFile(len(beta), []string{"sub1", "beta.dat"})...)
	filesList = append(filesList, makeFile(31, []string{".pad", "31"})...)
	filesList = append(filesList, makeFile(len(gamma), []string{"sub2", "gamma.dat"})...)
	filesList = append(filesList, makeFile(len(delta), []string{"sub2", "delta.dat"})...)
	filesList = append(filesList, makeFile(96, []string{".pad", "96"})...)
	filesList = append(filesList, makeFile(len(epsilon), []string{"epsilon.dat"})...)
	filesList = append(filesList, makeFile(len(zeta), []string{"zeta.dat"})...)
	filesList = append(filesList, makeFile(10, []string{".pad", "10"})...)
	filesList = append(filesList, 'e')

	// Info dict intentionally uses non-sorted key order to force agents to
	// slice raw bytes for info_hash rather than re-encoding.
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
