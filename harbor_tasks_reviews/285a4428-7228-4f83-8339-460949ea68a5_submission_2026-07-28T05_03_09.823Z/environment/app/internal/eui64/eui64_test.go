package eui64

import "testing"

func TestFFFEInserted(t *testing.T) {
	iid, err := InterfaceID("aa:bb:cc:dd:ee:ff")
	if err != nil {
		t.Fatal(err)
	}
	if iid&0x000000ffff000000 != 0x000000fffe000000 {
		t.Errorf("ff:fe not inserted in the middle: %016x", iid)
	}
}

func TestDeterministic(t *testing.T) {
	a, _ := InterfaceID("52:54:00:12:34:56")
	b, _ := InterfaceID("52:54:00:12:34:56")
	if a != b {
		t.Error("interface id must be deterministic")
	}
}

func TestRejectsBad(t *testing.T) {
	if _, err := InterfaceID("52:54:00:12:34"); err == nil {
		t.Error("short hardware address should be rejected")
	}
}
