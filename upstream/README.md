# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. [One](#open), about a size check, is open. Seventeen are settled: four in 0.4.9, one in 0.4.12, three in 0.6.3, six [in 0.7.0](#settled-in-070) and two [in 0.8.0](#settled-in-080) and one [since](#settled-after-080). The first five each have a patch that proposed a fix.

## Open

- **Padded pools accept a map without rows or columns** ([tinymind #473](https://github.com/danmcleran/tinymind/issues/473)). The size checks of the four windowed pools promise that every window holds an input pixel. With padding they also accept an input of 0 rows or 0 columns, where a window holds none. The port then gives -128 for the maximum and 0 for the average. tinymind (C++) had the same gap, and its padded maximum read outside of the empty input. It is being fixed there first. No real model has such a layer.

## Settled after 0.8.0

- **The comment on `log2_q16` gives too small an error** ([tinymind #470](https://github.com/danmcleran/tinymind/issues/470)). `src/int8/uncertainty.rs` said that the error is below 4 in units of 1/65,536 and reaches 3.09. The first is right, and [now proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-other-tables-and-what-is-computed-from-them), but it reaches 3.49 for 1,089,415, which gives 1,314,329. tinymind (C++) gives the same results, and its comment on `qLog2Q16` said that the error is below 3. No result was wrong. Both comments now say below 4 (tinymind `1f545d7`, tinymind-rs `acb4080f`).

## Settled

**Thirteen of these were bugs.** Average pooling silently gave a wrong result for a very large window or map, and the classification head's softmax did for logits very far apart. The eleven without a patch are described [below](#settled-in-063). The other three were corrections to text.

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
| None | `src/qformat.rs`, `src/qlearn.rs` | **No learning.** `QLearner` refused every rate in a format without integer bits. | Refused at compile time since 0.7.0 |
| None | `src/qformat.rs`, the networks | **A wrong result.** Networks added biases with the wrong sign in the same formats. | Refused at compile time since 0.7.0 |
| None | `src/int8/uncertainty.rs` | **A wrong result.** `QTemporalUncertainty` counted a flip on every frame for a class above 65,535. | Refused at compile time since 0.7.0 |
| None | `src/int8/bridge.rs`, `src/int8/train.rs` | **Wrong results.** The conversions through floats didn't round some values to nearest. | Fixed in 0.7.0 |
| None | `src/int8/calibration.rs` | **A wrong table.** `build_mel_filterbank` cut a band's start and length to 16 bits for more than 65,535 bins. | Refused at compile time since 0.7.0 |
| None | `src/int8/calibration.rs` | **A wrong value.** `build_hann_window` gave 0 for a periodic window of one sample. | Fixed in 0.7.0 |
| None | `src/int8/detection.rs` | **Two wrong answers.** `boxes_always_valid` said yes for an anchor with a NaN for its middle, and for a negative size scale that makes some boxes empty. | Fixed in 0.8.0 |

The first four fixes went in as [#235](https://github.com/danmcleran/tinymind-rs/pull/235), and the one for the pools was then replaced by [#237](https://github.com/danmcleran/tinymind-rs/pull/237). The proofs here now cover [that code too](https://danmcleran.github.io/tinymind-rattle/what-is-proved#averages-of-any-size).

tinymind (C++) had the same bug in its average pools, up to version 28.0. It is fixed there by [#399](https://github.com/danmcleran/tinymind/pull/399).

The softmax's fix is [#252](https://github.com/danmcleran/tinymind-rs/pull/252). Reading it turned up a second mistake in the same function, which had no patch here: the sum of the `exp`s could wrap for 128 classes or more in Q8.8. Since [#253](https://github.com/danmcleran/tinymind-rs/pull/253), also in 0.4.12, that many don't compile. tinymind (C++) had both, and fixed them in 28.4, with [#416](https://github.com/danmcleran/tinymind/pull/416) and [#418](https://github.com/danmcleran/tinymind/pull/418). [The proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-softmax-of-the-classification-head) covers the fixed function.

These patches are kept as a record. The first four are against `1c8d28e` (v0.4.8-1) and the fifth against `0efbf6c` (v0.4.10). They don't apply to later versions.

## Settled in 0.6.3

The proofs of 0.6.2 didn't refuse any of these. The first two were found by going through the contracts for conditions that the crate doesn't enforce: one contract described the wrong result as it was, and the other had a condition that ruled it out. The third turned up while its contract was being written.

- **`int16x8::QAdd`** wrapped the sum of its two rescaled inputs, where `int8::QAdd` holds it within 32 bits. With a left shift of 16 and both input multipliers `i32::MAX`, 32767 + 32767 gave -1, not 16384. Only settings written by hand could do this: by calculation, those from `calibration::build_add` can't. tinymind (C++) holds the sum since 29.0, with [#435](https://github.com/danmcleran/tinymind/pull/435), and tinymind-rs since [#308](https://github.com/danmcleran/tinymind-rs/pull/308). The contract says `saturated 32` now.
- **`ScheduledSampling::select_input`** multiplied the steps that are left by 1000 in a `usize`, which wraps for a schedule of more than `usize::MAX / 1000` steps. On 32 bits that is 4,294,967. Just past it, step 0 always gave the prediction, where it should always give the true value. That was run on 64 bits, where no real schedule is so long. tinymind (C++) had the same bug ([#449](https://github.com/danmcleran/tinymind/issues/449)), fixed with [#450](https://github.com/danmcleran/tinymind/pull/450) in 29.2. tinymind-rs has the same fix, with [#309](https://github.com/danmcleran/tinymind-rs/pull/309). The contract holds for a schedule of any length now.
- **`frame_statistics`** gave two wrong variances. If the mean of the sampled accumulators was 2²⁰ or more away from the center, the variance came out as 0. A calibrator's first frame takes the bias as the center, so 40 inputs were enough: accumulators of 1,295,400 and 955,040 without a bias gave a target variance of 0, where 28,961,232,400 is right, and a target of 0 turns adaptation off for that channel. And if the mean square was 2⁵⁵ or more while the mean was almost at the center, the variance came out as `i64::MIN`, where it should be held at `i64::MAX`. That took accumulators near 2 · 10⁸. Both were run on 0.6.2. tinymind (C++) gave the same, and it was reported there as [#451](https://github.com/danmcleran/tinymind/issues/451). The fix is [#452](https://github.com/danmcleran/tinymind/pull/452), in 29.2, and [#310](https://github.com/danmcleran/tinymind-rs/pull/310) in tinymind-rs. The variance is now [proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved#test-time-adaptation) to be within two units of the exact one.

## Settled in 0.7.0

[#317](https://github.com/danmcleran/tinymind-rs/pull/317) brought the first four into tinymind-rs, as commit `69ca8537`, and [#319](https://github.com/danmcleran/tinymind-rs/pull/319) the other two.

- **`QLearner` ignored every rate in a format without integer bits**, such as Q1.15 or Q1.31. Its setters keep a learning rate or a discount only if it is from 0 to 1. In such a format 1 can't be represented and wrapped to -1, so no value passed. With `QValue<i16, 15>`, asking for 0.5 left a rate of 0, and the learner never learned. That was run on 0.6.3. No example uses Q-learning in such a format. tinymind (C++) had the same check and gave the same result ([#455](https://github.com/danmcleran/tinymind/issues/455)). Since [PR 460](https://github.com/danmcleran/tinymind/pull/460) there, and #317 here, the 1 of such a format doesn't compile.

  This turned up while the check got its contract. The contract held as the code was, since it spoke of the format's own 1, wrapped or not. Now `one` is proved to be exactly 1.

- **Networks added biases with the wrong sign in the same formats.** The code multiplies each bias weight by `V::ONE`, which was -1 there. A `MultilayerPerceptron<QValue<i16, 15>, Linear, Linear, 1, 1, 1>` with weights of 0.5, an output bias of 0.25 and the input 0.5 gave -0.125, and 0.375 is right. That was run on 0.6.3. tinymind (C++) gave the same ([#457](https://github.com/danmcleran/tinymind/issues/457)). The session that works on tinymind-rs found it while it looked at #455. The proofs here didn't: the contracts of the networks multiply by the format's own 1 too, so they described the wrong result as it was. The same two pull requests settle it.

- **`QTemporalUncertainty` counted a flip on every frame for a class above 65,535.** `observe` in `src/int8/uncertainty.rs` keeps the predicted class of each of its last four frames as a `u16`, and compares it with the whole index. With 65,537 classes and a stream that predicts class 65,536 every time, `flips` was 65,536, the largest value, from the second frame on, where 0 is right. That was run on 0.6.3. The session that works on tinymind (C++) found it there, and [PR 458](https://github.com/danmcleran/tinymind/pull/458) refuses more than 65,536 classes at compile time, as #317 does here. The proofs didn't report it: the contract of `observe` said that the class is stored modulo 2^16, so it described the wrong result as it was. Now it says that the class itself is stored.

- **The conversions through `f32` didn't round half away from zero, as their comments say.** `round_float_to_int` in `src/int8/bridge.rs` added 0.5 to an `f32` and dropped the fraction, but the sum is itself rounded. Of all `f32` values below 2^30 in size, that was wrong for 0.49999997 and its negative, which gave 1 and -1, and for each odd whole number from 2^23 to 2^24, which moved by one. So a Q16.16 value with such a raw word came back from `qvalue_to_float` and `float_to_qvalue` changed by one: 8,388,609 as 8,388,610. That was run on 0.6.3 for every such word. tinymind (C++) had the same code in `cpp/qbridge.hpp` and gave the same results ([#459](https://github.com/danmcleran/tinymind/issues/459)). Both now add the largest float below one half in place of one half, or in C++ compare the fraction with one half if the compiler keeps extra precision. The sum is [proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved#rounding-an-f32-to-the-nearest-whole-number) to give the nearest whole number for every `f32`.

  Int8 training with `f32` or `f64` deltas rounded the same way, in `round_product` in `src/int8/train.rs` and in `QTrainValue::round` in `cpp/qtrain.hpp`. Run in C++, `float` went wrong for the same two examples, and `double` for 0.49999999999999994. The session that works on tinymind-rs found that place, and it has the same fix. The contract of `round_product` speaks of Q formats only, so nothing here claimed that the float version was right.

- **`build_mel_filterbank` cut a band's start and length to 16 bits** ([tinymind #463](https://github.com/danmcleran/tinymind/issues/463)). In `src/int8/calibration.rs` it stored them with `first as u16` and `length as u16`. With more than 65,535 bins, a band can start past bin 65,535 or cover more bins than that, and the builder still returned `Some`. At 16 kHz with 8 bands from 20 to 8000 Hz and `N` = 262,144, the last band came out as start 4,928 and length 60,608, where 70,464 and 60,608 are right. With one band it was 328 and 65,208, where 328 and 130,744 are right. With `N` = 131,072 it takes a band that reaches above half the sample rate: one from 0 to 16,000 Hz got the length 0, where 65,536 is right. Those were run on `69ca8537`. tinymind (C++) had the same casts in `buildQMelFilterbank` in `cpp/qmel.hpp` and gave the same numbers. The layer that reads these tables, `QLogMelSpectrogram`, refuses more than 65,535 bins at compile time in both, so no spectrogram of the libraries is wrong. Only code that uses the tables in another way could be.

  This turned up while the builder got its contract, which held for at most 65,535 bins and said so. Since 0.7.0 such a size doesn't compile, and the contract needs no condition. tinymind (C++) returns 0 and writes nothing since 29.3, with [PR 464](https://github.com/danmcleran/tinymind/pull/464).

- **`build_hann_window` gave 0 for a periodic window of one sample**, where `torch.hann_window` gives 1. The session that works on tinymind (C++) found it there, and PR 464 fixed it too. The proofs didn't report it: the contract said what the formula gives, so it described the wrong result as it was. Now it says 32767, which stands for 1.0.

## Settled in 0.8.0

Both are in `boxes_always_valid` in `src/int8/detection.rs`, which is meant to say yes only if no int8 encoding can decode to an empty or non-finite box. Each made it say yes when that isn't so. They turned up in the round that proved the rest of it. tinymind (C++) had both, up to 29.3 ([#466](https://github.com/danmcleran/tinymind/issues/466)). They are fixed there in [#467](https://github.com/danmcleran/tinymind/pull/467), and in tinymind-rs in [#324](https://github.com/danmcleran/tinymind-rs/pull/324), commit `8cbd2310`. tinymind-rs 0.8.0 has the fix.

- **A NaN for the middle of an anchor.** The function keeps the largest size of the outermost middles with `magnitude > largest`, which is false for a NaN, so the NaN was passed over. With a middle of NaN, 0.7.0 says yes, and `decode` gives a box with `ymin: NaN, ymax: NaN`. Now a middle that isn't finite gives a no.
- **A negative size scale.** The first entry of a table of half sizes was taken as the narrowest and the last as the widest. With a negative scale, or -0.0, the builder gives a table that falls. With a box scale of 0.05, a size scale of -0.05 and an anchor of size 0.2 at 0.5, 0.7.0 says yes, and encoding 127 decodes to a box from 0.5 to 0.5. The session that works on tinymind (C++) found this one. Now the smaller of the two entries is taken as the narrowest.

The function still reads only the first and last entry of each table, so [its contract](https://danmcleran.github.io/tinymind-rattle/what-is-proved#boxes-that-are-never-empty) has the condition that each table rises or falls throughout. The two conditions that stood for these bugs are gone.

#324 also makes the two builders for Gaussian anomaly scores refuse a fit that has no usable tables, such as one with a NaN for a weight. The proofs didn't turn that up: their contracts gave the tables that the code made.

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches) explains each.
