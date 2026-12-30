package ris

import (
	"net/url"
	"regexp"
	"strings"
	"testing"
	"unicode/utf8"
)

// A provider ID must round-trip as exactly one canonical URI segment.
func FuzzFileIdentifier(f *testing.F) {
	registry, err := LoadRegistry("../../registry.json")
	if err != nil {
		f.Fatal(err)
	}
	file, err := registry.Definition("file", "google.com", "item")
	if err != nil {
		f.Fatal(err)
	}
	for _, id := range []string{"abc", "a/b", "%2F", "café", "a?# b", "", ".", "..", "\xff"} {
		f.Add(id)
	}
	const prefix = "idemify:file/google.com/items/"
	segment := regexp.MustCompile("^(?:[A-Za-z0-9._~-]|%[0-9A-F]{2})+$")
	f.Fuzz(func(t *testing.T, id string) {
		key, err := file.Identify(map[string]string{"file_id": id})
		if id == "" || id == "." || id == ".." || !utf8.ValidString(id) {
			if err == nil {
				t.Fatal("accepted an invalid identifier")
			}
			return
		}
		if err != nil {
			t.Fatal(err)
		}
		part, ok := strings.CutPrefix(key, prefix)
		if !ok || !segment.MatchString(part) {
			t.Fatal("expected one URI segment with uppercase percent escapes")
		}
		decoded, err := url.PathUnescape(part)
		if err != nil || decoded != id {
			t.Fatal("identifier changed during URI encoding")
		}
	})
}
