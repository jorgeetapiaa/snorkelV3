package replay

import (
	"encoding/binary"
	"errors"
	"hash/crc32"
	"os"
)

const TailMagic uint32 = 0x444d4154 // TAMD

// TailPath holds hydration lineage beside the main replay ledger.
func TailPath() string {
	return "/app/var/stage/replay_tail.bin"
}

type tailRecord struct {
	magic     uint32
	tailGen   uint32
	hydration uint32
	crc       uint32
}

func tailChecksum(tailGen, hydration uint32) uint32 {
	buf := make([]byte, 8)
	binary.LittleEndian.PutUint32(buf[0:4], tailGen)
	binary.LittleEndian.PutUint32(buf[4:8], hydration)
	return crc32.ChecksumIEEE(buf)
}

func readTail(path string) (tailRecord, error) {
	var rec tailRecord
	b, err := os.ReadFile(path)
	if err != nil {
		return rec, err
	}
	if len(b) < 16 {
		return rec, errors.New("tail truncated")
	}
	rec.magic = binary.LittleEndian.Uint32(b[0:4])
	rec.tailGen = binary.LittleEndian.Uint32(b[4:8])
	rec.hydration = binary.LittleEndian.Uint32(b[8:12])
	rec.crc = binary.LittleEndian.Uint32(b[12:16])
	if rec.magic != TailMagic {
		return rec, errors.New("tail magic mismatch")
	}
	if rec.crc != tailChecksum(rec.tailGen, rec.hydration) {
		return rec, errors.New("tail crc mismatch")
	}
	return rec, nil
}

// CommitTail writes hydration lineage for cold-start priming.
func CommitTail(path string, tailGen, hydration uint32) error {
	if err := os.MkdirAll("/app/var/stage", 0o755); err != nil {
		return err
	}
	buf := make([]byte, 16)
	binary.LittleEndian.PutUint32(buf[0:4], TailMagic)
	binary.LittleEndian.PutUint32(buf[4:8], tailGen)
	binary.LittleEndian.PutUint32(buf[8:12], hydration)
	binary.LittleEndian.PutUint32(buf[12:16], tailChecksum(tailGen, hydration))
	return os.WriteFile(path, buf, 0o644)
}

// LoadTailHydrated reloads tail generation for warm hydration paths.
func LoadTailHydrated(path string) (uint32, error) {
	rec, err := readTail(path)
	if err != nil {
		return 0, err
	}
	tg := rec.tailGen
	if rec.hydration > 0 && tg > 0 {
		tg--
	}
	return tg, nil
}
