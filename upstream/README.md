# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. Each entry had a patch that proposed a fix. **All four are settled in tinymind-rs 0.4.9**, and nothing is open.

**One of them was a bug: average pooling silently gave a wrong result for a very large window or map.** The other three were corrections to text.

| Patch | File | What | In 0.4.9 |
|---|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test said that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. | Corrected |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment listed only the first proofs. | Rewritten |
| `0003-rounded-divide-doc` | `src/int8/anomaly.rs` | `rounded_divide(a, b)` said that it gives `round(a / b)` for every `b` above 0. Where `\|a\| + b / 2` doesn't fit an `i32`, the sum saturates, and the result can be too close to zero: `i32::MIN / 1` gives -2,147,483,647. Its two callers stay far below that, so no result of the crate was wrong. | Documented |
| `0004-pool-size-check` | `src/int8/pool.rs`, `src/int16x8.rs` | **A wrong result.** The average pools added up in an `i32`, and nothing checked that the sum fits. `int16x8::QGlobalAvgPool2D` over 512 × 512 values of 10000 gave -6384, and over 256 × 256 values of -32768 it gave 32767. The patch refused larger windows and maps at compile time. | Fixed in another way: they are added up in an `i64`, so any size works |

The fixes went in as [#235](https://github.com/danmcleran/tinymind-rs/pull/235), and the last one was then replaced by [#237](https://github.com/danmcleran/tinymind-rs/pull/237). The proofs here now cover [that code too](https://danmcleran.github.io/tinymind-rattle/what-is-proved#averages-of-any-size).

tinymind (C++) had the same bug in its average pools, up to version 28.0. It is fixed there by [#399](https://github.com/danmcleran/tinymind/pull/399).

The patches are kept as a record. All are against `1c8d28e` (v0.4.8-1), and don't apply to later versions.

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches) explains each.
