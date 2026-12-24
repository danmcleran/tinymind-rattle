# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. Each entry has a patch that proposes a fix. **One is open. The first four are settled in tinymind-rs 0.4.9.**

## Open

| Patch | File | What |
|---|---|---|
| `0005-softmax-far-apart-logits` | `src/head.rs` | **A wrong result.** `SoftmaxCrossEntropyLoss::probabilities` takes `exp` of `z - largest`, which should be at most 0. If the two are further apart than half the format's range, the difference wraps to a value above 0, and its `exp` is large. |

In 0.4.10, whose results these are:

| Format | Logits | Probabilities | Should be |
|---|---|---|---|
| Q8.8 | 50, -50 | 1, 0 | 1, 0 |
| Q8.8 | 70, -70 | -0.0078, -1.0039 | 1, 0 |
| Q8.8 | 100, -60, 0 | -0.0078, -1.0039, 0 | 1, 0, 0 |
| Q16.16 | 20000, -20000 | 0.0028, 0.9972 | 1, 0 |

`predict` compares the logits, so the predicted class is right. Training uses the probabilities, so its deltas are wrong. The documentation says that no format overflows however large the logits grow.

No logit is above the largest one, so the difference can be above 0 only when it wrapped, and then the class is far more than 6 behind. The patch gives such a class the probability 0, as `softmax_exp` does from -6 down. Every other result stays the same bit for bit, and `f32` and `f64` aren't affected. It adds a test, which fails without the change, and tinymind-rs's comparison of the heads with tinymind (C++) still passes. It is against `0efbf6c` (v0.4.10).

tinymind (C++) computes the same difference in the same way, in `cpp/densehead.hpp`, and says the same of large logits. Run at `f0a4cba`, it gives the same wrong probabilities for 70 and -70, and for 100 and -60.

The proof of [`softmax_exp`](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-softmaxs-exp) covers every input, and says that the result is at most 1 for inputs of at most 0. The bug is that `probabilities` doesn't keep to that.

## Settled

**One of these was a bug: average pooling silently gave a wrong result for a very large window or map.** The other three were corrections to text.

| Patch | File | What | In 0.4.9 |
|---|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test said that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. | Corrected |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment listed only the first proofs. | Rewritten |
| `0003-rounded-divide-doc` | `src/int8/anomaly.rs` | `rounded_divide(a, b)` said that it gives `round(a / b)` for every `b` above 0. Where `\|a\| + b / 2` doesn't fit an `i32`, the sum saturates, and the result can be too close to zero: `i32::MIN / 1` gives -2,147,483,647. Its two callers stay far below that, so no result of the crate was wrong. | Documented |
| `0004-pool-size-check` | `src/int8/pool.rs`, `src/int16x8.rs` | **A wrong result.** The average pools added up in an `i32`, and nothing checked that the sum fits. `int16x8::QGlobalAvgPool2D` over 512 × 512 values of 10000 gave -6384, and over 256 × 256 values of -32768 it gave 32767. The patch refused larger windows and maps at compile time. | Fixed in another way: they are added up in an `i64`, so any size works |

The fixes went in as [#235](https://github.com/danmcleran/tinymind-rs/pull/235), and the last one was then replaced by [#237](https://github.com/danmcleran/tinymind-rs/pull/237). The proofs here now cover [that code too](https://danmcleran.github.io/tinymind-rattle/what-is-proved#averages-of-any-size).

tinymind (C++) had the same bug in its average pools, up to version 28.0. It is fixed there by [#399](https://github.com/danmcleran/tinymind/pull/399).

These four patches are kept as a record. All are against `1c8d28e` (v0.4.8-1), and don't apply to later versions.

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches) explains each.
