---
title: What Rattle needed
layout: default
nav_order: 3
---

# What Rattle needed
{: .no_toc }

Rattle accepted almost all of tinymind-rs as it is. The exceptions are in this page, with how each is handled. None of them changes tinymind-rs itself.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

## Rattle's `std`, even for `#![no_std]` code

tinymind-rs is `#![no_std]`, but its first line of Rattle failed:

```text
error: nothing named `fmt` is in scope
  --> tinymind/src/qformat.rs:29:11
   |
29 | use core::fmt;
```

Rattle's `core` has no `fmt`. A crate whose root is a `.rs` file and that depends on Rattle's `std` reads `core::` and `alloc::` as `std::`, so the fix is a dependency in `tinymind/BUILD.bazel`, with no change to the source. Rattle only targets x86-64 Linux, so this costs nothing here.

## No constant that depends on a generic parameter

This is the main one. Rattle [refuses](https://github.com/anthropics/rattle/blob/main/rattle/tests/dialect/README.md#limits) a constant whose value depends on a generic parameter:

```text
error: a constant can't depend on a generic parameter, except to forward a
       bound's constant, or its impl's const parameter (a `usize` in a trait's impl)
   --> tinymind/src/qformat.rs:269:35
    |
269 |             pub const ONE: Self = Self::from_int(1);
```

tinymind-rs uses such constants in three ways, and `rewrite.py` changes each one mechanically, in every file.

### Associated constants become functions

`Q16_16::ZERO`, the `Scalar` trait's `ZERO` and `ONE`, `FIXED_BITS`, and the `CHECK` constants that assert a layer's dimensions all depend on a const generic such as `FRAC`.

```rust
// tinymind-rs
pub const ZERO: Self = Self::from_raw(0);

// What Rattle builds
pub const fn zero() -> Self {
    Self::from_raw(0)
}
```

A constant that was inherent becomes a `const fn`, and one in a trait or a trait's impl a plain `fn`. Every `X::ZERO` becomes `X::zero()`.

### `const { .. }` blocks become plain blocks

tinymind-rs checks shapes at compile time, 118 times, with inline `const` blocks:

```rust
// tinymind-rs
const { assert!(NODES > 0 && FEATURES > 0, "a tree needs nodes and features") };

// What Rattle builds
{ assert!(NODES > 0 && FEATURES > 0, "a tree needs nodes and features") };
```

### Repeated values are bound first

`[V::ZERO; OUT]` repeats a constant. `[V::zero(); OUT]` would repeat a call, which an array's repeated value can't be in Rattle. So the value gets a name first. It is `Copy`, as every `Scalar` is:

```rust
// tinymind-rs
outputs: [V::ZERO; OUT],

// What Rattle builds
outputs: { let z = V::zero(); [z; OUT] },
```

## Tests

`rewrite.py` also leaves out the items that are only there for the documentation or for the `libm` feature, and it changes how the integration tests read their goldens. Where a test opens its file as it runs, it compiles it in with `include_str!`, so it needs no files. Two tests are patched. `tta_sweep` builds an array on the heap directly, because Rattle's library can't turn a boxed slice into a boxed array. `transformer_sweep` doesn't compare the lines about the sinusoidal position tables. Rattle has a `sin` and a `cos` of its own, and in three of those float tables their last bits differ from the C library's. All the int8 results match. `float_mlp`, which trains float networks with `tanh` and `exp`, is left out for the same reason. `itests/BUILD.bazel` lists the others.

## Hand patches

tinymind-rs 0.9.0 split its largest files. A file that this page names may now be a small one with a folder of the same name beside it, and what is described here is in one of the two: `int8/calibration.rs`, for example, is now the files in `int8/calibration/`.

Two constructors in `int8/uncertainty.rs`, `QScoreHistogram::new` and `QTemporalUncertainty::new`, were `const fn`s that filled an array with a trait's `ZERO`. A `const fn` can't call a trait's `zero()`, so `patches/int8__uncertainty.rs.patch` drops their `const`. Nothing in tinymind-rs calls them in a const context.

Files with contracts have patches too, which add them. A contract needs a `.rt` file, and there the only condition is `cfg(test)`. So the patch of `int8.rs` also settles its two others: the module that needs `std` is always in, and `FOUR_ROWS`, which asks for 32-bit atomics, is `true`, as it is on x86-64. It also writes `(2..=31).contains(&shift)` as two comparisons, in two places, since the contract of `contains` can't be seen there. In `int8/requantize.rs`, `SINGLE_ROUNDING` is `false`, as it is without the compiler flag that sets it, and `true` in the copy of the sources that `sync.sh` makes for `once/`, and one more `contains` is two comparisons. In the int8 softmax, one closure has a contract, and so names its result type. The patches of `int8/features.rs` and `int8/anomaly.rs` settle such choices too, as on x86-64, and the second drops a function that only Kani uses. The first has a few small changes more, described below. No other line of code changes in the second, nor in `int8/microfrontend.rs`. The patch of `int16x8.rs` settles three such choices, and writes six calls of `contains` as comparisons. In its softmax, a `for` loop finds the row's greatest value in place of the iterator's `max`, whose result Rattle's library says nothing about. `int8/palette.rs` has one more such call, and `int8/weight_blob.rs`, `int8/int4.rs` and `int8/conv_general.rs` need no change but the contracts. The patches of `int8/add.rs` and `int8/conv.rs` settle one choice each, `DIRECT` and `BLOCKS`, which are `true` on x86-64. In the first, four attributes that inline a function on some processors only are plain ones, and one more `contains` is two comparisons. There and in `int8/compose.rs`, `int8/conv.rs` and `recurrent.rs`, ten functions name the type of an iterator or a closure that was an `impl Trait` parameter, so that their contracts can speak of it. `int8/conv.rs` has a few more changes, described below, all of them for its pointwise layers, and one closure there has a contract, and so a body in braces. In `int8/uncertainty.rs`, three constants of traits are functions, since a contract can't be given to a constant.

The same patch rewrites the loops of the int8 dense layer, for the sake of [its proof]({{ site.baseurl }}/what-is-proved#the-int8-dense-layer):

- `for (out4, w) in (&mut outs4).zip(&mut rows4)` becomes `while let (Some(out4), Some(w)) = (outs4.next(), rows4.next())`. The code goes on to use what the two iterators have left, and after the `for` the proof has no facts about that.
- `outs.iter_mut().zip(rows)` becomes `core::iter::zip(outs, rows)`, in the two loops that write outputs. The method borrows the slice once more, and the proof isn't told how that second borrow ends. The function takes the slice itself.

The patch of `int8/conv.rs` does the same to the loops of the pointwise layers: three `for` loops over two chunk iterators become `while let`, and the loops over what is left, and the one that writes four outputs, use `core::iter::zip`. Three more changes there are for [the same proof]({{ site.baseurl }}/what-is-proved#pointwise-convolution):

- `pointwise_filter_pair` takes its three pairs apart in its body and not in its parameter list, where Rattle allows no pattern beside a contract.
- The loop over pairs of filters, which stays as it was, also counts its rounds in a variable, `taken`. A proof that a loop ends needs a number that goes down, and Rattle shows none of an iterator that is only known by its trait.
- For an image of one pixel, `output.iter_mut().flatten().next()` becomes `output.as_flattened_mut().first_mut()`, and the input's side `input.as_flattened().first()`. Rattle's library doesn't say what a `flatten` that is dropped early leaves in the rows that it didn't reach.

In the same file, `folded_bias` takes a filter's weights as a slice, in place of an iterator, so that its contract can say that it [never panics]({{ site.baseurl }}/what-is-proved#which-functions-never-panic). The callers that hold a filter as nested arrays flatten it.

The size checks of the int8 convolutions, the depthwise and pointwise layers and the int16 convolutions have one more `assert!`, that a product of two or three of their sizes fits a machine word. It is the product that the code computes next, or that a function which it calls computes. A map or a filter for which it doesn't fit is larger than the memory.

The patch of `int8/batchnorm.rs` rewrites its loops for the same reason, from `input.iter().zip(output.iter_mut())` to `core::iter::zip(output, input)`. When a zip ends, the proof is told how the borrows on its left end, but not those on its right, so the output has to come first.

The patch of `int8/pool.rs` changes loops too. The windowed layers write `out_row.into_iter()` for `out_row.iter_mut()`, which hands the borrow over in place of borrowing once more. `QGlobalAvgPool2D` folds over each row by itself, in place of all pixels at once, since Rattle's library has no lemmas for `flatten`. And `padding_fits` takes two of its pairs apart in its body and not in its parameter list, as above. The patch of `int8/matmul.rs` writes `into_iter()` too, and those of `int8/embedding.rs`, `int8/layout.rs`, `int8/resize.rs` and `int8/minmax.rs` put the output first in a `core::iter::zip`. The bilinear resize in `int8/resize.rs` also zips with that function, but with its counter first, as it was.

The transpose in `int8/layout.rs` copies a row with `for (o, &v) in out.by_ref().zip(row).take(n)`. Rattle's library doesn't say what a dropped `take` leaves in an iterator that it borrowed, so the patch loops over `row.take(n)` and calls `out.next()` for each value. The two would differ only if a row ended early, since the `zip` would then have used up one more place of the output. The proof shows that no row does.

The patch of `int8/palette.rs` changes `decode_run`. It copies the table into its array with `lut.get_mut(i)` for each value, in place of zipping `lut.iter_mut().take(n)` with the values, for the reason above. The loop over groups of eight is a `while let`, and three loops write `into_iter()` for `iter_mut()`.

The patch of `int8/fft.rs` settles one build choice, as on x86-64: `SKIP_SATURATION`, a shortcut for processors without 32-bit atomics, is `false`. [The FFT's contract]({{ site.baseurl }}/what-is-proved#the-fft) holds either way. In `QRFft1D` the outputs are split with `split_at_mut_checked` instead of `split_first_chunk_mut`, whose contract doesn't say that writes to the part reach the whole. That gives slices, so the stages, which take arrays, work on two local copies. The patch of `int8/attention.rs` changes the order of some `zip`s: four loops that write the output now have it on the left. When a `zip` ends, Rattle's library says what becomes of what is left on its left side, but not on its right. In `lut_softmax`, two chains that take a maximum and a sum are loops. The maximum starts at -128 in place of the 0 that the original gives for an empty row, where nothing is written anyway. The patch of `qlearn.rs` gives the trait `QValues` three ghost members, which exist only in proofs, and `best_action` compares with methods in place of `>` and `!=`, as below.

The patch of `activation.rs` settles build choices as well. It keeps the `f32` and `f64` activations that use the standard library, and drops those for the `libm` crate. The traits `Activation` and `Scalar` have ghost members too, and the patches of `connection.rs` and `network.rs` add contracts.

`Scalar` has four methods more than in tinymind-rs. One is `at_most_zero`, for [the proof of `Relu`]({{ site.baseurl }}/what-is-proved#relu). It gives `self <= Self::zero()`, which is what `Relu` had there, and the Q formats give the same answer by comparing raw values, as their derived `<=` does. The other three are `above`, `at_most` and `differs_from`, which give `self > other`, `self <= other` and `self != other` in the same way. `argmax`, `clip_gradient`, the softmax, the prototype head, the checks of `setting.rs` and Adam call them where the original has `>` or `!=`, or `<` with the two sides swapped. So `argmax` asks for a `Scalar` here, not just for something that can be compared, and all of its callers have one. `clip_gradient` takes its two bounds apart in its body, since a function with a contract can't do that in its parameters, and `update_connection` does the same with its three rates. The patch of `head.rs` settles the same build choices as that of `activation.rs`, and compares raw values too, where `softmax_exp` compares with -6. The patch of `recurrent.rs` adds contracts.

For `f32` and `f64`, six methods of `Scalar` are written out once more, with the very bodies that the trait gives them: `at_most_zero`, `above`, `at_most`, `differs_from` and the two rounded products. Rattle proves a trait's body only for a type that leaves the method's ghost member as it is.

The dot products and distances in 64 bits, which came with tinymind-rs 0.5.0, need a few more changes in `qformat.rs` and `head.rs`:

- `Scalar::dot_sum` takes an iterator of pairs there. A trait's method can't say here what an iterator that it is given will yield, so this copy has two methods, `dot_sum` for two arrays and `dot_sum_column` for one column of the weights. Each makes the same iterator that its caller made, and hands it to the same private function.
- That function, `dot`, multiplies inside its three loops, in place of a `map` over the iterator before them.
- Two sums are compared with `dot_above` and `distance_below`, in place of `>` and `<` on pairs, as above.
- `limited_difference` is written out for the formats that saturate, with the body of the trait's default. Its contract isn't the default's.
- The closures that `feed_forward` and `train` hand to `evaluate` have contracts.

The training of int8 layers, in `int8/train.rs`, came with 0.6.0. Its patch adds contracts, and gives the private traits `TrainArith` and `Sums` ghost members. The code changes in these ways:

- The constants of the two traits (`FLOAT`, `FRAC`, `LARGEST` and `EMPTY`) are functions, and `TrainArith` asks for a `Scalar`, whose contracts the proofs use. Four `const fn`s that work out limits are plain functions, so what they check at compile time in tinymind-rs is checked here when the code runs.
- `for_each_channel` borrows the function that it calls, and has plain loops in place of `for_each`. Rattle's library doesn't say what a function that `for_each` was given has become at the end, nor that what a dropped closure borrowed stays as it was left. So each caller keeps its closure in a variable.
- Three comparisons with zero call `differs_from`, as above.
- In the convolutions, the closure that adds up one input's exact delta calls a function, `exact_input_delta`, that holds its loops. A function can have a contract of its own, for any starting sum.
- The pools' iterator chains (`flat_map`, `find`, `fold` and `flatten`) are loops, in four new functions: `exact_pool_delta`, `first_equal`, `add_to_first` and `add_to_window`. Two comparisons of `Option`s, whose `==` has no contract in Rattle's library, are matches.
- The tests in the documentation of its hidden modules are gone.

- Some calculations of a limit or a place use `wrapping_shr`, `wrapping_shl` and `wrapping_add`, and the pools' windows are worked out by `window_of` and `taps_of`, which saturate. A closure can't state a condition of its own, so what it calls has to return for any argument. The contracts show that nothing wraps or saturates where the sizes fit. For the same reason, `exact_input_delta` and `step_channel` return early if a place leaves a machine word.

In `qformat.rs`, `mul_int` has a contract too.

More changes are there so that the code can be [proved never to panic]({{ site.baseurl }}/what-is-proved#which-functions-never-panic), and none changes a result:

- The generic sums of the Q formats (`dot` and four more) return 0 for a format that isn't allowed, which tinymind-rs refuses to compile, and `dot` adds with `wrapping_add`. A trait's method can't state a condition that the trait doesn't have. So this makes the promise hold for every type that Rattle can name.
- The softmax loss in `head.rs` returns early for more classes than the type can add up, which tinymind-rs also refuses to compile. The trait `SoftmaxExp` is in a small module in Rattle's own dialect. There a trait's constant can be named in a contract, and in the Rust dialect it can't.
- `Connection` in `connection.rs` and `RangeObserver` in `int8/calibration/scales.rs` have their `Debug` written out, with the output of the derived one. The mark that covers what `derive` writes refuses `Debug`, which a macro writes.
- `Dense::update` in `network.rs` goes through the weights row by row, with the functions that the other networks use, in place of one loop over all of them.

In `int8.rs`, the closure that adds up `dot_with_zero_point` takes its pair apart in its body, for the reason given above. The closures that hand a sum to a requantizer say in a contract that they panic only if the requantizer does.

The patch of `int8/recurrent.rs` gives the trait `CellStorage` one more hidden method, `widen`, which turns a cell state into an `i32`. The LSTM calls it where it called `into()`. The trait allows only `i8` and `i16`, and for both `widen` is `i32::from`. `Into` is a trait of the library, whose contract says nothing about the number that comes out, so the proof needed a method with a contract of its own. The five closures there have contracts, and name their result types.

The patch of `int8/sequence.rs` does the same for the trait `SvdfState`, with `widen` in place of `into()` in three places. Two more lines of `QSvdf::step` are written another way. A contract can't name a trait's constants, so where the code said `v.clamp(S::MIN, S::MAX)` it now says `S::saturate(v).widen()`, which clamps to the same two numbers. And the loop over `filters.by_ref().take(RANK)` now counts to `RANK` and calls `filters.next()` each time, because Rattle doesn't tell the proof what a `Take` leaves behind. Both loops stop early if no filter is left, and take the same filters.

In `int8/attention.rs`, `centered_sum` adds up its products in two `while` loops, where tinymind-rs has `zip`, `map` and `fold`. Rattle's library says that a zip returns only if each of its iterators returns from every state that it could be in. For the columns that the layers pass, it is known only for an iterator that runs out. The loops ask both iterators in the same order, through a helper, `next_pair`, and a second one, `centered_product`, is the body of the closure. The number that goes down is the count of what the first iterator still has.

In `int8/resize.rs`, `QResizeBilinear2D` loops over `zip(output, 0..OH as i32)` where tinymind-rs has `zip(0i32.., output)`, and likewise for the columns. The step of a range without an end may panic, at the largest `i32`, so Rattle's library doesn't promise that it returns. Here it never gets that far, but a loop can't tell the library so. The output comes first because Rattle doesn't tell the proof what a `zip` leaves behind when its first iterator stops.

The patch of `int8/cross_attention.rs` changes no code. It gives the one closure there, in `part`, a contract and a result type. The patch of `int8/ssm.rs` changes none either, and does the same for the two closures that go into `step`.

A contract can't name a trait's constants, so in `qformat.rs` the hidden constants `MIN_RAW` and `MAX_RAW` of the trait `QFormatRaw` are functions, `min_raw()` and `max_raw()`, that return the same numbers. A third, `frac()`, returns `FRAC`, which stays beside it. `int8/bridge.rs` calls them where it named the constants, and is not changed otherwise. The macro that implements the trait takes four more parameters, which only its contracts read.

The patch of `int8/mel.rs` changes no code. It gives the one closure there, `windowed`, a contract and a result type.

A closure with a contract can't take its argument apart where it names it. So in `int8/features.rs`, two closures that were `|(&re, &im)| bin_power(re, im)` now take the pair as `bin` and take it apart in their first line. The closure that adds up cubes does the same with its `&v`. Three others that ignore an argument call it `_h` or `_l`, not `_`. In the same file, `time_stats_levels` writes out four fields that are 0, in place of `..QTimeStatsResult::default()`, since the contract of a derived `default` can't promise that it returns. None of that changes what the code does.

The patch of `int8/fomo.rs` changes one line of code. `cell_class.get(next) == Some(&class)` is a `matches!` that compares the two classes, because `==` on two `Option`s has no contract in Rattle's library. The answer is the same.

The patch of `int8/detection.rs` changes two lines of code. `suppress` names the type of the function that it is given, `S`, where it had `impl Fn(..)`, because a contract can only speak of a type with a name. And `for q in &mut quads` becomes `while let Some(q) = quads.next()`, since the code goes on to use the iterator's remainder, as in the dense layer. The test that compares the detector with the C++ can't be built by Rattle yet, but with these two changes it passes under rustc. `QDetectionBox` has its `Default` written out, where upstream derives it, since a derived one can't promise that it returns. The closures that read the scores have contracts.

The patch of `int8/weight_blob.rs` changes three conditions. `le16(blob, 4) != Some(version)` and its neighbor are a `matches!` each, because of the same `==` on two `Option`s, and `(-31..=31).contains(&rq.shift)` is two comparisons, since `contains` has no contract either. The answers are the same.

The patch of `int8/uncertainty.rs` moves two constants, `LAGS` and `LAG_WEIGHTS`, from the `impl` of `QTemporalUncertainty` to the module. In a proof, a constant of an `impl` has no known value, and one of a module does.

The patch of `optimizer.rs` gives the private trait of the optimizers four ghost members, one for each of its methods. It settles the build choices for floats like that of `activation.rs`. The trait that the two float optimizers share has a ghost member too, and the macro that writes them takes the format as one more parameter. The macro in `activation.rs` that writes `Tanh` and `Sigmoid` takes two more parameters, which only their contracts read.

The patches of `int8/calibration.rs` and `int16x8/calibration.rs` add contracts, and change a few things that leave every result as it is. Two range checks with `contains` are two comparisons each, as in `int8/weight_blob.rs`. The two `build_lut` functions name the type of the closure that they take, which their contracts speak of. The two builders for Q formats call `Q::frac()` in place of `Q::FRAC`, since a contract can't name a trait's constant. And an import that rustdoc alone reads is dropped.

In the same two files, the longest builders are split up, since a proof about one loop at a time is shorter. What was a closure or the body of a loop is a function of its own with a contract. In `build_mel_filterbank`, one finds a band's first and last bin and one writes its weights. `build_diag_gaussian_anomaly` has one that floors a variance, one that adds up the logarithms, and one that tests whether a component's means and variances are usable. It tests all components before it computes any table. Those of `build_gaussian_anomaly` factor the covariance matrix, invert the factor, find the scale, add up a row, and round the offsets, and its two work arrays belong to one component now. The diagonal entry of the factor comes after the loop over its row, not in the loop's last round. `build_ssm_params` had a closure that is a function now. `build_sigmoid_int16_table` decides with an `if` whether an entry is the last one. `fold_batch_norm` has one loop over the weights and one over the biases, where tinymind-rs goes over both together. Each does the same operations on the same numbers in the same order. Under rustc, the builders with split loops and `build_sigmoid_int16_table` gave the same results as the originals, bit for bit, on 1.4 million random inputs. The two Gaussian builders have changed since, and were compared again on 9 million random fits, of which 15% are refused. Some of those had a NaN, an infinity or a negative number in them.

The patch of `network.rs` moves one method. Rattle refuses a generic method of a trait if its bound is a trait with ghost members, and `train`, in the private trait of the stacks, is generic over the optimizer. So it has a trait of its own here, `TrainsWith`, with the optimizer as a parameter of the trait. Code that names its layers trains them as before. Generic code that trains any stack, which tinymind-rs allows, can't be written against this copy, since that trait is private. Only the test `float_mlp` does so, and it is left out anyway. The macro that wrote a whole `impl` for each depth now writes only the functions in it, since the contract of each depth is spelled out next to them. The closure in `back_signal` has a contract too.

The same patch changes how a stack draws its weights. Upstream, the private trait of the stacks has a method `initialize`, which takes a `&mut dyn FnMut() -> V`, and nothing can be said of what a call of that gives. A generic function's contract can speak of the function that it is given, but a trait's generic method can't. So the trait has a method `row_mut` in its place, which lends the connections of one input or bias neuron at a time, and the constructor of `NeuralNetwork` goes through the rows and draws. The order is the same, and so is what the caller sees. The number of outputs, a constant of that trait upstream, is a method, `output_count`, since a contract can't name the value of a trait's constant. In `recurrent.rs`, two loops over `iter_mut().flatten()` are two nested loops each.

Three more changes in `recurrent.rs` and `recurrent/cells.rs` came with 0.9.0, which has one type for the three recurrent networks:

- The methods that read and set weights are there once and not twice. Upstream, an Elman network has methods of the same names in another `impl`, since its weights have no index for the gate. Here a trait, `GateWeights`, turns a cell's weights into what such a method returns.
- The number type is a parameter of the trait `Cell`, and not of its members.
- `recurrent_deltas`, which has a body in that trait upstream, is written out for each kind of cell.

In the calibration modules, the checks that look for a value to refuse are loops in place of `find`, whose contract isn't in reach, and a `match` stands where the code has `map_err`. `build_dense`, which is one loop upstream, is split into functions that find the scales, the weights and the biases, for the reason above. So the copy checks all scales before it rounds the first weight. The result is the same, the error included.

The patch of `int8/compose.rs` borrows exactly the channels that it writes, `y.get_mut(OFFSET..OFFSET + CI)`, and zips them with the input. The original takes the channels from `OFFSET` on, or skips to them, and stops when the input ends. Rattle's library doesn't say what becomes of the places that a zip leaves over, so the proof couldn't tell that the other channels stay as they were. `QConcatSlice` also copies one element at a time in place of a whole array, since the contract of `first_chunk_mut` doesn't say that what is written there ends up in the slice. In `QMul`, the closure that multiplies takes the two zero points as `i8`s and widens them itself, so that its proof sees how small they are. The original widens them once, before the loop.

The patch of `int8/layernorm.rs` puts the output first in two zips, and adds up the mean and the variance with `for` loops in place of `map` and `sum`.

In `tree.rs`, `.ok().and_then(|c| scores.get_mut(c))` becomes two `if let`s. If a closure that holds a `&mut` is never called, the proof isn't told that what it borrows stays as it was.

In `is_valid` of the packed tree, `child_ok` stood inside the function. A macro writes it, and in Rattle a macro can't write a contract inside a body, so `child_ok` is a function of its own here. Q-learning's check of a rate calls `at_most`, as described above, where the original has `<=`.

`NeuralNetwork::predicted_class` called `argmax` on the `as_ref()` of the last layer's sums. The library's `AsRef` has no contract, so here the private trait of the stacks has a method `predicted_class` that calls `argmax` on the array itself.

The packed tree reads its tag from a function, `leaf_tag()`, that returns the same number as the constant `LEAF_TAG`, since a trait's constant can't have a contract.

None of these rewrites is meant to change a result. Nothing proves that. The evidence is that the same tests pass, among them, for every layer whose code was rewritten but `QSlice` and the detector, one that compares it with tinymind (C++) or is a unit test of its own. `QSlice` has its contract, and no test here, and the detector's test runs under rustc only. tinymind-rs doesn't need the rewrites. What the proofs did turn up there is listed in [`upstream/`](https://github.com/danmcleran/tinymind-rattle/tree/main/upstream).

## One build setting

tinymind's tests check a decision tree in a constant, `const _: () = assert!(GBDT.is_valid());`. A constant that runs the crate's own `const fn`s needs `const_eval = True` in the crate's rule.

## The trade-off

Under rustc, an invalid format such as `QValue<i32, 40>`, or a tree with no nodes, fails to compile. In what Rattle builds, the same check runs when the code does, and aborts. That's why these changes live in the experiment, not in tinymind-rs.

With the two constructors in `int8/uncertainty.rs` and the constants in `int8/train.rs` changed too, the rewritten sources still compile with rustc and pass the same 144 unit tests, so the rewrite changes no result.
