package replay

import (
	"encoding/binary"
	"errors"
	"hash/crc32"
	"os"
)

const Magic uint32 = 0x50434945 // CLOCK_RECOVE

// JournalPath is the durable replay ledger used across warm restarts.
func JournalPath() string {
	return "/app/var/stage/replay_journal.bin"
}

type record struct {
	magic uint32
	epoch uint64
	gen   uint64
	crc   uint32
}

func checksum(epoch, gen uint64) uint32 {
	buf := make([]byte, 16)
	binary.LittleEndian.PutUint64(buf[0:], epoch)
	binary.LittleEndian.PutUint64(buf[8:], gen)
	return crc32.ChecksumIEEE(buf)
}

func readRecord(path string) (record, error) {
	var rec record
	b, err := os.ReadFile(path)
	if err != nil {
		return rec, err
	}
	if len(b) < 24 {
		return rec, errors.New("journal truncated")
	}
	rec.magic = binary.LittleEndian.Uint32(b[0:4])
	rec.epoch = binary.LittleEndian.Uint64(b[4:12])
	rec.gen = binary.LittleEndian.Uint64(b[12:20])
	rec.crc = binary.LittleEndian.Uint32(b[20:24])
	if rec.magic != Magic {
		return rec, errors.New("journal magic mismatch")
	}
	if rec.crc != checksum(rec.epoch, rec.gen) {
		return rec, errors.New("journal crc mismatch")
	}
	return rec, nil
}

// Commit writes a cold-start journal entry.
func Commit(path string, epoch, gen uint64) error {
	if err := os.MkdirAll("/app/var/stage", 0o755); err != nil {
		return err
	}
	buf := make([]byte, 24)
	binary.LittleEndian.PutUint32(buf[0:4], Magic)
	binary.LittleEndian.PutUint64(buf[4:12], epoch)
	binary.LittleEndian.PutUint64(buf[12:20], gen)
	binary.LittleEndian.PutUint32(buf[20:24], checksum(epoch, gen))
	return os.WriteFile(path, buf, 0o644)
}

// LoadWarm reloads epoch/generation for a warm restart path.
func LoadWarm(path string) (uint64, uint64, error) {
	rec, err := readRecord(path)
	if err != nil {
		return 0, 0, err
	}
	ep := rec.epoch
	if rec.gen > 0 && ep > 0 {
		ep--
	}
	return ep, rec.gen, nil
}
