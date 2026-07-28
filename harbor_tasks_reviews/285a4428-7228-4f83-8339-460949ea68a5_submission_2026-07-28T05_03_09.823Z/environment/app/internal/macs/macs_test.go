package macs

import "testing"

func TestColonForm(t *testing.T) {
	got, err := Normalize("AA:BB:CC:0D:EE:0F")
	if err != nil || got != "aa:bb:cc:0d:ee:0f" {
		t.Fatalf("got %q, %v", got, err)
	}
}

func TestHyphenForm(t *testing.T) {
	got, err := Normalize("aa-bb-cc-dd-ee-ff")
	if err != nil || got != "aa:bb:cc:dd:ee:ff" {
		t.Fatalf("got %q, %v", got, err)
	}
}

func TestBareForm(t *testing.T) {
	got, err := Normalize("AABBCCDDEEFF")
	if err != nil || got != "aa:bb:cc:dd:ee:ff" {
		t.Fatalf("got %q, %v", got, err)
	}
}

func TestNonHexRejected(t *testing.T) {
	if _, err := Normalize("zz:bb:cc:dd:ee:ff"); err == nil {
		t.Fatal("that is not a hardware address")
	}
}
