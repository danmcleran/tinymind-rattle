# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. Each entry has a patch that proposes the fix. None has been applied there.

**One of them is a bug: average pooling silently gives a wrong result for a very large window or map.** The other three are corrections to text. The third of those is about a private function that breaks the promise in its documentation, but only for numbers that nothing in tinymind-rs passes to it.

| Patch | File | What |
|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test says that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment lists only the first proofs. |
| `0003-rounded-divide-doc` | `src/int8/anomaly.rs` | `rounded_divide(a, b)` says that it gives `round(a / b)` for every `b` above 0. Where `\|a\| + b / 2` doesn't fit an `i32`, the sum saturates, and the result can be too close to zero: `i32::MIN / 1` gives -2,147,483,647. Its two callers stay far below that, so no result of the crate is wrong. The patch only says so in the documentation. |
| `0004-pool-size-check` | `src/int8/pool.rs`, `src/int16x8.rs` | **A wrong result.** The average pools add up in an `i32`, and nothing checks that the sum fits. `int16x8::QGlobalAvgPool2D` over 512 × 512 values of 10000 gives -6384, and over 256 × 256 values of -32768 it gives 32767. The [proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-same-with-16-bit-values) holds up to 65,535 values for int16 and 16,711,935 for int8, and both bounds are exact. The patch refuses larger windows and maps at compile time, as the layers do for sizes that don't match, and says so in the documentation. |

The patch for the pools also refuses large maps whose values happen to be small enough to add up. Adding in an `i64` would accept them, at some cost on small processors.

All are against `1c8d28e` (v0.4.8-1), and each applies alone:

```sh
cd ../tinymind-rs
git apply ../tinymind-rattle/upstream/0001-sqrt-test-comment.patch
```

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#one-hand-patch) explains each.
