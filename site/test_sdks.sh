#!/bin/sh
set -eu
expected=idemify:file/google.com/items/abc
check() {
    actual=$("$@")
    test "$actual" = "$expected" || { echo "$1 returned $actual" >&2; exit 1; }
    echo "$1 produced $actual"
}
check python sdk/python/example.py registry.json
check node sdk/typescript/dist/example.js registry.json
(cd sdk/go && check go run ./examples/identify ../../registry.json)
(cd sdk/rust && check cargo run --quiet --example identify -- ../../registry.json)
