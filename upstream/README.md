# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. **Three are open**, all in 0.6.2. The five settled ones each have a patch that proposed a fix. Four were settled in 0.4.9 and one in 0.4.12.

## Open

**All are bugs.** The first two were found by going through the contracts for conditions that the crate doesn't enforce. The proofs didn't refuse the code: one contract describes the wrong result as it is, and the other has a condition that rules it out. The third turned up while its contract was being written, and that contract too describes the wrong results as they are. None has a patch here.

| File | What | Status |
|---|---|---|
| `src/int16x8.rs` | **A wrong result.** `int16x8::QAdd` wraps the sum of its two rescaled inputs, where `int8::QAdd` holds it within 32 bits. With a left shift of 16 and both input multipliers `i32::MAX`, 32767 + 32767 gives -1, not 16384. Only settings written by hand can do this: by calculation, those from `calibration::build_add` can't. The contract says `wrapped 32`. | tinymind (C++) gives 16384: it holds the sum since 29.0, with [#435](https://github.com/danmcleran/tinymind/pull/435). Fixed in tinymind-rs too, with [#308](https://github.com/danmcleran/tinymind-rs/pull/308), but not in a release yet. Once it is, the contract can say `saturated 32` |
| `src/training.rs` | **A wrong choice.** `ScheduledSampling::select_input` multiplies the steps that are left by 1000 in a `usize`, which wraps for a schedule of more than `usize::MAX / 1000` steps. On 32 bits that is 4,294,967. Just past it, step 0 always gives the prediction, where it should always give the true value. That was run on 64 bits, where no real schedule is so long. The contract asks for `total_decay_steps * 1000 < 2 ^ usize_bits`. | tinymind (C++) had the same bug ([#449](https://github.com/danmcleran/tinymind/issues/449)). It is fixed there, for a schedule of any length, with [#450](https://github.com/danmcleran/tinymind/pull/450), but not in a release yet. tinymind-rs has the same fix, with [#309](https://github.com/danmcleran/tinymind-rs/pull/309), also not in a release yet. Once it is, the contract needs no such condition |
| `src/int8/tta.rs` | **Two wrong results** in `frame_statistics`, the variance of a channel over a frame. If the mean of the sampled accumulators is 2²⁰ or more away from the center, the variance comes out as 0. A calibrator's first frame takes the bias as the center, so 40 inputs are enough: accumulators of 1,295,400 and 955,040 without a bias give a target variance of 0, where 28,961,232,400 is right, and a target of 0 turns adaptation off for that channel. And if the mean square is 2⁵⁵ or more while the mean is almost at the center, the variance comes out as `i64::MIN`, where it should be held at `i64::MAX`. That takes accumulators near 2 · 10⁸. Both were run on 0.6.2. Besides, the variance is only near the exact one if the mean is far from the center, since the mean is rounded to 1/4096 before it is squared: calculated from the formula, deviations of 1,000,003, 1,000,010 and 1,000,021 give 217.7, where 54.9 is right. | tinymind (C++) 29.1 gives the same wrong results. Reported there as [#451](https://github.com/danmcleran/tinymind/issues/451). The fix proposed in it isn't enough: a mean of about 2²⁷·⁵ or more from the center still gives 0. Once a tinymind-rs release has the fix, the contract can say what is right |

## Settled

**Two of these were bugs.** Average pooling silently gave a wrong result for a very large window or map, and the classification head's softmax did for logits very far apart. The other three were corrections to text.

| Patch | File | What | Outcome |
|---|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test said that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. | Corrected |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment listed only the first proofs. | Rewritten |
| `0003-rounded-divide-doc` | `src/int8/anomaly.rs` | `rounded_divide(a, b)` said that it gives `round(a / b)` for every `b` above 0. Where `\|a\| + b / 2` doesn't fit an `i32`, the sum saturates, and the result can be too close to zero: `i32::MIN / 1` gives -2,147,483,647. Its two callers stay far below that, so no result of the crate was wrong. | Documented |
| `0004-pool-size-check` | `src/int8/pool.rs`, `src/int16x8.rs` | **A wrong result.** The average pools added up in an `i32`, and nothing checked that the sum fits. `int16x8::QGlobalAvgPool2D` over 512 × 512 values of 10000 gave -6384, and over 256 × 256 values of -32768 it gave 32767. The patch refused larger windows and maps at compile time. | Fixed in another way: they are added up in an `i64`, so any size works |
| `0005-softmax-far-apart-logits` | `src/head.rs` | **A wrong result.** `SoftmaxCrossEntropyLoss::probabilities` takes `exp` of `z - largest`, which should be at most 0. If the two were further apart than half the format's range, the difference wrapped to a value above 0, and its `exp` is large. The logits 70 and -70 in Q8.8 gave the probabilities -0.0078 and -1.0039. The patch gives such a class the probability 0. | Fixed in this way, in 0.4.12 |

The first four fixes went in as [#235](https://github.com/danmcleran/tinymind-rs/pull/235), and the one for the pools was then replaced by [#237](https://github.com/danmcleran/tinymind-rs/pull/237). The proofs here now cover [that code too](https://danmcleran.github.io/tinymind-rattle/what-is-proved#averages-of-any-size).

tinymind (C++) had the same bug in its average pools, up to version 28.0. It is fixed there by [#399](https://github.com/danmcleran/tinymind/pull/399).

The softmax's fix is [#252](https://github.com/danmcleran/tinymind-rs/pull/252). Reading it turned up a second mistake in the same function, which had no patch here: the sum of the `exp`s could wrap for 128 classes or more in Q8.8. Since [#253](https://github.com/danmcleran/tinymind-rs/pull/253), also in 0.4.12, that many don't compile. tinymind (C++) had both, and fixed them in 28.4, with [#416](https://github.com/danmcleran/tinymind/pull/416) and [#418](https://github.com/danmcleran/tinymind/pull/418). [The proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-softmax-of-the-classification-head) covers the fixed function.

These patches are kept as a record. The first four are against `1c8d28e` (v0.4.8-1) and the fifth against `0efbf6c` (v0.4.10). They don't apply to later versions.

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches) explains each.
