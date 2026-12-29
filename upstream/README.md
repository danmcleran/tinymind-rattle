# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. **[Three are open](#open).** Eight are settled: four in 0.4.9, one in 0.4.12 and three in 0.6.3. The first five each have a patch that proposed a fix.

## Open

- **`QLearner` ignores every rate in a format without integer bits**, such as Q1.15 or Q1.31. Its setters keep a learning rate or a discount only if it is from 0 to 1 (`is_in_unit_interval` in `src/qlearn.rs`). In such a format 1 can't be represented and wraps to -1, so no value passes. With `QValue<i16, 15>`, asking for 0.5 leaves a rate of 0, and the learner never learns. That was run on 0.6.3. No example uses Q-learning in such a format. tinymind (C++) has the same check and gives the same result, so the fix starts there: [#455](https://github.com/danmcleran/tinymind/issues/455), which proposes to refuse such a format at compile time.

  This turned up while the check got its contract. The contract holds as the code is, since it speaks of the format's own 1, wrapped or not.

- **Networks add biases with the wrong sign in the same formats.** The code multiplies each bias weight by `V::ONE`, which is -1 there. A `MultilayerPerceptron<QValue<i16, 15>, Linear, Linear, 1, 1, 1>` with weights of 0.5, an output bias of 0.25 and the input 0.5 gives -0.125, and 0.375 is right. That was run on 0.6.3, and in `QValue<i16, 14>` the result is right. tinymind (C++) gives the same: [#457](https://github.com/danmcleran/tinymind/issues/457). The session that works on tinymind-rs found it while it looked at #455. The proofs here didn't: the contracts of the networks multiply by the format's own 1 too, so they describe the wrong result as it is.

- **The conversions through `f32` don't round half away from zero, as their comments say.** `round_float_to_int` in `src/int8/bridge.rs` adds 0.5 to an `f32` and drops the fraction, but the sum is itself rounded. Of all `f32` values below 2^30 in size, that is wrong for 0.49999997 and its negative, which give 1 and -1, and for each odd whole number from 2^23 to 2^24, which moves by one. So a Q16.16 value with such a raw word, which an `f32` holds exactly, comes back from `qvalue_to_float` and `float_to_qvalue` changed by one: 8,388,609 as 8,388,610. That was run on 0.6.3 for every such word. No 16-bit format is affected on that round trip, which is [proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-same-through-floating-point). tinymind (C++) has the same code in `cpp/qbridge.hpp` and gives the same results, so the fix starts there: [#459](https://github.com/danmcleran/tinymind/issues/459). Dropping the fraction first and then comparing what is left with one half is right for each of those `f32` values.

  Int8 training with `f32` or `f64` deltas rounds the same way, in `round_product` in `src/int8/train.rs` and in `QTrainValue::round` in `cpp/qtrain.hpp`. Run in C++, `float` goes wrong for the same two examples, and `double` for 0.49999999999999994. The session that works on tinymind-rs found that place. The contract of `round_product` speaks of Q formats only, so nothing here claimed that the float version is right.

## Settled

**Five of these were bugs.** Average pooling silently gave a wrong result for a very large window or map, and the classification head's softmax did for logits very far apart. The three without a patch are described [below](#settled-in-063). The other three were corrections to text.

| Patch | File | What | Outcome |
|---|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test said that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. | Corrected |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment listed only the first proofs. | Rewritten |
| `0003-rounded-divide-doc` | `src/int8/anomaly.rs` | `rounded_divide(a, b)` said that it gives `round(a / b)` for every `b` above 0. Where `\|a\| + b / 2` doesn't fit an `i32`, the sum saturates, and the result can be too close to zero: `i32::MIN / 1` gives -2,147,483,647. Its two callers stay far below that, so no result of the crate was wrong. | Documented |
| `0004-pool-size-check` | `src/int8/pool.rs`, `src/int16x8.rs` | **A wrong result.** The average pools added up in an `i32`, and nothing checked that the sum fits. `int16x8::QGlobalAvgPool2D` over 512 × 512 values of 10000 gave -6384, and over 256 × 256 values of -32768 it gave 32767. The patch refused larger windows and maps at compile time. | Fixed in another way: they are added up in an `i64`, so any size works |
| `0005-softmax-far-apart-logits` | `src/head.rs` | **A wrong result.** `SoftmaxCrossEntropyLoss::probabilities` takes `exp` of `z - largest`, which should be at most 0. If the two were further apart than half the format's range, the difference wrapped to a value above 0, and its `exp` is large. The logits 70 and -70 in Q8.8 gave the probabilities -0.0078 and -1.0039. The patch gives such a class the probability 0. | Fixed in this way, in 0.4.12 |
| None | `src/int16x8.rs` | **A wrong result.** `int16x8::QAdd` wrapped the sum of its two rescaled inputs. | Fixed in 0.6.3 |
| None | `src/training.rs` | **A wrong choice.** `ScheduledSampling::select_input` went wrong for a schedule of more than `usize::MAX / 1000` steps. | Fixed in 0.6.3 |
| None | `src/int8/tta.rs` | **Two wrong results.** The variance of a channel over a frame could come out as 0 or as `i64::MIN`. | Fixed in 0.6.3 |

The first four fixes went in as [#235](https://github.com/danmcleran/tinymind-rs/pull/235), and the one for the pools was then replaced by [#237](https://github.com/danmcleran/tinymind-rs/pull/237). The proofs here now cover [that code too](https://danmcleran.github.io/tinymind-rattle/what-is-proved#averages-of-any-size).

tinymind (C++) had the same bug in its average pools, up to version 28.0. It is fixed there by [#399](https://github.com/danmcleran/tinymind/pull/399).

The softmax's fix is [#252](https://github.com/danmcleran/tinymind-rs/pull/252). Reading it turned up a second mistake in the same function, which had no patch here: the sum of the `exp`s could wrap for 128 classes or more in Q8.8. Since [#253](https://github.com/danmcleran/tinymind-rs/pull/253), also in 0.4.12, that many don't compile. tinymind (C++) had both, and fixed them in 28.4, with [#416](https://github.com/danmcleran/tinymind/pull/416) and [#418](https://github.com/danmcleran/tinymind/pull/418). [The proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-softmax-of-the-classification-head) covers the fixed function.

These patches are kept as a record. The first four are against `1c8d28e` (v0.4.8-1) and the fifth against `0efbf6c` (v0.4.10). They don't apply to later versions.

## Settled in 0.6.3

The proofs of 0.6.2 didn't refuse any of these. The first two were found by going through the contracts for conditions that the crate doesn't enforce: one contract described the wrong result as it was, and the other had a condition that ruled it out. The third turned up while its contract was being written.

- **`int16x8::QAdd`** wrapped the sum of its two rescaled inputs, where `int8::QAdd` holds it within 32 bits. With a left shift of 16 and both input multipliers `i32::MAX`, 32767 + 32767 gave -1, not 16384. Only settings written by hand could do this: by calculation, those from `calibration::build_add` can't. tinymind (C++) holds the sum since 29.0, with [#435](https://github.com/danmcleran/tinymind/pull/435), and tinymind-rs since [#308](https://github.com/danmcleran/tinymind-rs/pull/308). The contract says `saturated 32` now.
- **`ScheduledSampling::select_input`** multiplied the steps that are left by 1000 in a `usize`, which wraps for a schedule of more than `usize::MAX / 1000` steps. On 32 bits that is 4,294,967. Just past it, step 0 always gave the prediction, where it should always give the true value. That was run on 64 bits, where no real schedule is so long. tinymind (C++) had the same bug ([#449](https://github.com/danmcleran/tinymind/issues/449)), fixed with [#450](https://github.com/danmcleran/tinymind/pull/450) in 29.2. tinymind-rs has the same fix, with [#309](https://github.com/danmcleran/tinymind-rs/pull/309). The contract holds for a schedule of any length now.
- **`frame_statistics`** gave two wrong variances. If the mean of the sampled accumulators was 2²⁰ or more away from the center, the variance came out as 0. A calibrator's first frame takes the bias as the center, so 40 inputs were enough: accumulators of 1,295,400 and 955,040 without a bias gave a target variance of 0, where 28,961,232,400 is right, and a target of 0 turns adaptation off for that channel. And if the mean square was 2⁵⁵ or more while the mean was almost at the center, the variance came out as `i64::MIN`, where it should be held at `i64::MAX`. That took accumulators near 2 · 10⁸. Both were run on 0.6.2. tinymind (C++) gave the same, and it was reported there as [#451](https://github.com/danmcleran/tinymind/issues/451). The fix is [#452](https://github.com/danmcleran/tinymind/pull/452), in 29.2, and [#310](https://github.com/danmcleran/tinymind-rs/pull/310) in tinymind-rs. The variance is now [proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved#test-time-adaptation) to be within two units of the exact one.

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches) explains each.
