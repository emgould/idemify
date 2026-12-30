# JSON registry snapshot — draft 0.1

[ADR-028](../decisions/ADR-028.md) implementation profile. One UTF-8 JSON object with exactly two fields: format (literal idemify-registry-0.1) and definitions (nonempty array of standalone resource definitions). See schemas/registry-snapshot.schema.json. Selectors (taxonomy, optional provider, node) must be unique. Missing provider is distinct from a provider string; empty/null provider is invalid. Export preserves all semantic fields. Source comments are omitted.

Exporter byte profile: sort definitions by taxonomy, provider (absent sorts as empty), node; recursively sort object keys by Unicode code point; Python json.dumps ensure_ascii=True, compact separators, no nonfinite values, one final LF. This is the founding exporter reproducibility profile, not RFC 8785 or a canonical resource identifier rule. Consumers need not require exact serialization. Snapshot format version is not a registry content version; pin source commits or exact snapshot bytes separately.

Generate locally: idemify registry export --output registry.json. CI validates and tests YAML, exports twice and compares bytes, uploads one snapshot plus generated selector-based vector fixtures, and all four SDK jobs consume that same artifact. No generated snapshot is committed. The [Checks workflow](../.github/workflows/check.yml) also assembles a [versioned release bundle](../RELEASE.md) with a commit ID and SHA256SUMS. Only a matching version tag and passing checks can create a draft prerelease. Publication is manual.

## Metadata whitespace

Definition and attribute descriptions must contain at least one character outside the whitespace set. References must contain no literal whitespace. The set combines Unicode White_Space with U+001C through U+001F and U+FEFF to cover the extra characters recognized by Python and ECMAScript. The schemas list the code points explicitly for portability. Validation preserves accepted strings verbatim. A percent-encoded space in a reference is allowed. These checks do not apply to caller-supplied resource attribute values.

## Reference syntax

Each reference follows the generic [RFC 3986 URI grammar](https://www.rfc-editor.org/rfc/rfc3986#appendix-A), including a scheme and optional fragment. The draft accepts an empty path even after a bare scheme such as `custom:`. Encode non-ASCII data as UTF-8 percent escapes. The check preserves spelling and does no network lookup, scheme-specific validation or normalization. A syntactically valid reference does not establish the identity of a live resource.

The schema pattern is mandatory even when a validator treats `format` as an annotation. Run `python tools/registry/generate_uri.py` after changing the grammar. CI checks both schemas and all four embedded SDK patterns for drift. Registry export also enforces unique selectors, template and attribute agreement, and the draft restriction on normalization. The shared snapshot fixtures exercise the exporter and SDKs.
