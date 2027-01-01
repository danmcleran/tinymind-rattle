---
title: What is proved
layout: default
nav_order: 4
---

# What is proved
{: .no_toc }

1. TOC
{:toc}

## The verdict

A proved Rattle build ends in a verdict: a theorem, checked by AnTT, that the executable meets its contract. Rattle's [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md) says that, assuming its trusted base is correct, every run of a verified executable:

- has no undefined behavior, for any input and any thread schedule;
- meets `main`'s contract.

The smoke program and the test harness here both get a verdict, and neither rests on an axiom. tinymind-rs is `#![forbid(unsafe_code)]`, so Rust already rules out undefined behavior in it, given a correct compiler and standard library. Rattle's proof goes further: it covers the machine code that runs, and the standard library code that tinymind calls, which is proved against its contracts. Those contracts, and the rest of the [trusted base](#what-is-trusted), are trusted instead.

## What isn't proved yet

- **Only as much about the results as the contracts say.** The verdict says that no run corrupts memory, not that a network computes the right thing. `main` in a `.rs` file can print, so it can promise nothing. What a function computes is proved only if the function has a contract. [Nearly all of them have one](#how-much-is-covered), but some of these say little, and the sections below tell what each leaves out.
- **Not that the code never aborts**, but where a contract says so. In Rattle's Rust dialect, an overflow, a bad index or a failed `assert!` aborts the process, as in a Rust debug build. 1,356 of the 1,458 functions in the files with contracts [say something about it](#which-functions-never-panic).
- **Not on a microcontroller.** Rattle only targets x86-64 Linux. The proofs are about MIR, Rattle's intermediate representation, and its backend's theorem carries them to x86 code. Nothing yet carries them to Arm.

## Which functions never panic

`#[total]` on a function says two things: every call returns, and none panics. An overflow, a bad index and a loop without an end would all break it. A function that needs something for that, such as a size that tinymind-rs checks when it compiles, has `total_if` and `panics_only_if` with a condition instead.

| Of the 1,458 functions in the files with contracts | Functions |
|---|---|
| Never panic, whatever the arguments | 663 |
| Never panic if the operations of the types they are given don't | 316 |
| State a condition for returning or for not panicking, or only that they don't panic | 377 |
| Say nothing about it | 102 |

A function that a macro writes for many types counts once. The table for 0.8.0 was slightly off: it gave the condition of a function to four declarations in traits that stand before one, so 82 of the 1,429 functions said nothing, not 78. It also had some generic functions in the first row. Some private helpers in the first two rows also have a `requires`, a condition that every caller is proved to meet.

The second row is about generic code, such as the networks, the optimizers and Q-learning. There, `#[total]` assumes the same of each method of the function's type parameters, and of each closure. The number types keep that promise: each operation of the Q formats and of the floats that such code can call is proved never to panic. So the statement holds for real networks. As a check, functions that train a softmax head on `f32` or Q16.16, a Q8.8 network with Adam, a layered `f32` network, and the deltas of an int8 dense layer in Q16.16 and in `f32` were proved never to panic.

A layer's `forward` function checks its sizes with an `assert!`, which tinymind-rs does when it compiles. These state the same sizes as their condition, so they are proved to return and not to panic for every layer that compiles, except where the list says that there is one more condition:

- the int8 and int16 max, average and global average pools;
- the int8 dense layers, `QDense` and `QDensePerChannel`, and both batch normalizations;
- the int8 convolutions, `QConv2D` and `QConv2DPerChannel`, if the values of one row of the input fit a machine word;
- the int8 depthwise and pointwise layers, if the pixels of a map do;
- the int16 convolutions and depthwise layers, with 64-bit and with 32-bit biases, if the weights of one filter do, and for 64-bit biases the values of the output;
- the grouped and dilated convolution, `QConv2DGeneral`;
- the transposed convolution, if its kernel has at least one row and one column, and if the rows and the columns of the output fit a machine word with the padding added;
- the int8 layers with packed 4-bit weights, dense, convolution and depthwise, if there are fewer weights than a machine word counts. The two convolutions also have the condition of the int8 layers above;
- the same three layers with a palette, if the bits of all the indices fit a machine word, with room for eight more indices. The two convolutions have the condition above as well;
- both resizing layers;
- padding, concatenation, slices, `QReduceMax` and `QArgMax`. Concatenation asks that a map's pixels fit a machine word too, as does the int16 global average pool;
- `QBatchMatMul`, if the entries of a matrix fit a machine word;
- `QLayerNorm1D`, with 1 to 2³¹ - 1 features;
- the LSTM and GRU cells and the LSTM over a sequence, for up to 65,793 inputs and as many units, the SVDF layer, for up to 65,793 inputs, and both state-space layers;
- the five self-attention layers and the two cross-attention layers. The softmax ones ask for at most 2³² rows to attend to, so that the sum of a row's table entries fits 64 bits;
- `QAdd`, `QSub` and `QMul`, their broadcast forms, `QMinMaxBroadcast`, `QPRelu` and the int16 `QAdd`. These work on a tensor of any shape, so for the ones that broadcast it is also assumed that the methods of the two tensor types don't panic. Those of the arrays that the crate allows don't, if the array's values can be counted by a machine word. The positional encoding has that condition too;
- `QTranspose`, for every size and all 24 orders;
- the int16 softmax, for up to 65,535 values;
- `QDetectionPostProcess`, the detector's last step. Its regular form needs a machine word to count the class scores, and one more than `MAX`;
- the three kinds of decision trees, if the conversions of the numbers that they compare to an `i32` don't panic.

A map with so many pixels that a machine word can't count them doesn't fit into memory, so the extra conditions exclude no real layer, and 2³² rows are out of reach of the devices that tinymind is for. In the plain and the packed convolutions, the sum of the four paddings has to fit a machine word too.

So every layer's `forward` says when it returns without a panic.

Training says it too. A step of the two-layer networks, the recurrent ones, the stacks of layers and the heads never panics, whatever the inputs, targets and weights are, if a machine word counts the outputs of an LSTM's or a GRU's gates. The functions that train an int8 layer have the conditions of the layer's sizes: the pixels and values of its maps fit a machine word, and its windows fit its input. A pooling window has at most 2³¹ − 1 taps. For the Q formats there is one more condition, on how much is added up: at most 2⁵⁵ products for a delta, and at most 2²⁴ pixels for a weight's step.

In the last row, 97 of the 102 are declarations: a trait names a function there and has no code for it. The proof is in each type's version. There are more of them than before because the kinds of cells and the requantizers of the 16x8 layers are traits now. The other five are code:

- three functions of a [Q-learning network](#q-values-from-a-network), which reads a state's inputs through a function that the caller stores in it. Nothing is known of such a function, not even that it returns;
- `DenseParams::rust_source`, which writes a layer as Rust source, and the conversion of a `CalibrationError` into an `io::Error`. Both allocate, and Rattle's library doesn't promise that they return.

Among what the calibration code does on a developer's computer, the builders of the int8 parameters never panic (`build_dense` if a machine word counts the weights), and neither does `quantize_multiplier`, whatever `f64` it gets, infinities and NaN included. `build_log_spaced_band_edges` panics only if it is asked for fewer than two edges. For that, each edge is proved to stay close to the last one before it is pulled back below it, so that a machine word has room for one more.

Forty breaks in the code were refused, among them a loop that doesn't advance, one that goes one place too far, a table that is read past its end, a sum that may overflow, an `assert!` on a type parameter's result, a scale's exponent that may leave 32 bits, a factor of 2⁰ where 2 to the 54th is needed, a bit of a logarithm that is out of range, a palette without the check of its width's lower limit, a pool that reads a tap beyond the checked size, weights read from the wrong place in a filter's stream, groups of nine weights where eight are packed, half a byte read where a whole one is needed, a size check that leaves out one factor, an attention head that starts where the next one should, an iterator that is asked twice, a gate past the last one, a history that is written one past its end, a suppression that counts a removed box twice, one that counts it without removing it, a pool's window whose end may wrap, a shift by all of a word's bits, a stack that leaves a layer one row too early, and a band edge whose power may go past the last edge. So were seventy-one conditions that are too weak, among them a max pool that forgets the padding below, an average pool that takes the padding above for it, a max pool without a condition on the rows, a grouped convolution that counts its kernel without the dilation, padding that forgets the bottom, a matrix product with any number of entries, layer normalization of longer rows, a slice past the end, 65,794 weights where 65,793 are allowed, a convolution without a condition on the length of a row, an output whose width is forgotten, a packed layer with one byte too many, a palette of 256 values, a cache that is one row too short, an attention layer without columns, an output that forgets its padding, a kernel without rows, an image with one row too many, a transpose that may name a dimension twice, a detector without a limit on its class scores, a softmax of 65,536 values, 2²⁶ pixels for a weight's step, a Q-table with one state, an LSTM with room for three gates in place of four, bands without room above their edges, and bands with any number of edges. One more break was refused only because a fact that the proof names had gone, so it doesn't count.

## The contracts

These operations on tinymind's fixed-point Q values are proved to compute the right raw value, and never to panic, for every input and every valid format:

| Operation | Proved result |
|---|---|
| `a + b`, `a - b` on `QValue` and `QValueRoundUp` | The exact sum or difference, wrapped to the storage width |
| `a + b`, `a - b` on `Saturating` | The exact sum or difference, clamped to the storage type |
| `a * b` on `QValue` | The exact product, rounded down, then wrapped |
| `a * b` on `QValueRoundUp` | The exact product, rounded to nearest with ties up, then wrapped |
| `a * b` on `Saturating` | The exact product, rounded as the format inside does, then clamped |
| `mul_round_toward_zero` | The exact product, rounded toward zero, then wrapped, or clamped on `Saturating` |
| `mul_round_nearest` | The exact product, rounded to nearest with ties away from zero, then wrapped, or clamped on `Saturating` |
| `a / b` on `QValue` and `QValueRoundUp` | The exact quotient, rounded toward zero, then wrapped. Dividing by zero gives the largest value for a positive dividend, the smallest for a negative one, and 0 for 0 |
| `a / b` on `Saturating` | The same, clamped instead of wrapped |
| `sqrt` | The exact root, rounded down; 0 for 0 and below. It always fits the format |
| `Saturating::mul_int(n)` | The exact product, clamped |
| `div_int(n)` | The exact quotient, rounded toward zero, then wrapped, or clamped on `Saturating`. Dividing by zero gives the largest value for a positive dividend, the smallest for a negative one, and 0 for 0 |

Three smaller ones have a contract about their result, and don't panic if the format is allowed: `pow2_neg`, described [below](#training-the-feed-forward-network), `fixed_bits`, the storage width less the fractional bits, and `is_within_zero_tolerance`, which is `true` exactly if the raw value is closer to 0 than 2^(FRAC - 7), or than 2 if there are 8 fractional bits or fewer. For the last two, three breaks and a false contract were refused.

Those on `Saturating` hold for either type inside it. All hold in `i32` and `i16`, and for any number of fractional bits: Rattle proves a generic function once, for every `FRAC`, so Q16.16 and Q8.8 are two cases of many.

The contract of `div_int` covers all of its cases:

```rust
#[total]
pub const fn div_int(self, n: i32) -> Self
    ensures quotient { ¬ (n ≡ pos 0) → result.field-0.field-0 ≡ saturated $bits (quotient self.field-0.field-0 n) }
    ensures by_zero_positive { n ≡ pos 0 → pos 0 <ℤ self.field-0.field-0 → result.field-0.field-0 ≡ greatest $bits }
    ensures by_zero_negative { n ≡ pos 0 → self.field-0.field-0 <ℤ pos 0 → result.field-0.field-0 ≡ least $bits }
    ensures zero_by_zero { n ≡ pos 0 → self.field-0.field-0 ≡ pos 0 → result.field-0.field-0 ≡ pos 0 }
```

- `#[total]`: it returns for every input, without a panic. So it never divides by zero, and no step overflows.
- `ensures`: what is true of the result. `≡` is equality, `→` is "implies", and `field-0` is how a contract names the field `.0` of a tuple struct.
- `saturated`, `wrapped`, `quotient`, `greatest` and `least` are Rattle's own definitions, over the integers. Its standard library's `saturating_add` and `wrapping_add` are proved against the first two.

The only quotient that doesn't fit is the smallest value divided by -1. The clamp is there for it, and the proof fails without it.

### Multiplication and its rounding

The product of two raw values has twice the fractional bits, so `*` has to drop `FRAC` of them. The spec, in `tinymind/specs/Lib.antt`, says how, in one line for both types:

```
rounded up frac product = floor_div (product +ℤ pos (cond up (2 ^ (frac - 1)) 0)) (2 ^ frac)
```

`floor_div` rounds down, also below zero. With `up`, half of the last place is added first, which rounds to nearest. `*` on `Saturating` then has this contract, where `$round_up` is `false` for `QValue` and `true` for `QValueRoundUp`:

```rust
fn product(self, rhs: Self) -> Self
    ensures { result.field-0.field-0 ≡ saturated $bits (specs.rounded $round_up FRAC (self.field-0.field-0 *ℤ rhs.field-0.field-0)) }
    total_if { specs.IsFormat $bits FRAC }
    panics_only_if { ¬ specs.IsFormat $bits FRAC }
```

The last two clauses are there because of [the trade-off]({{ site.baseurl }}/what-rattle-needed#the-trade-off): under rustc a format with too many fractional bits doesn't compile, but here it is checked when the code runs. `*` panics for such a format, and is proved to panic for no other reason.

As tinymind (C++) does, `*` on `Saturating` clamps the product *before* it rounds, to the format's bounds scaled by 2^`FRAC`. The contract says what a reader expects, that the rounded product is clamped. That the two are the same is the main lemma of the proof, `clamp_round` in `proofs/Rounding.antt`.

### Division

The quotient of two raw values has no fractional bits left, so `/` first multiplies the dividend by 2^`FRAC`, in a type twice as wide. The contract, here on `QValue`, has the same four cases as that of `div_int`:

```rust
fn ratio(self, rhs: Self) -> Self
    ensures quotient { ¬ (rhs.field-0 ≡ pos 0) → result.field-0 ≡ wrapped $bits (quotient (self.field-0 *ℤ pos (2 ^ FRAC)) rhs.field-0) }
    ensures by_zero_positive { rhs.field-0 ≡ pos 0 → pos 0 <ℤ self.field-0 → result.field-0 ≡ greatest $bits }
    ensures by_zero_negative { rhs.field-0 ≡ pos 0 → self.field-0 <ℤ pos 0 → result.field-0 ≡ least $bits }
    ensures zero_by_zero { rhs.field-0 ≡ pos 0 → self.field-0 ≡ pos 0 → result.field-0 ≡ pos 0 }
```

It has the two clauses about the format too. Read side by side, the contracts show two things that are easy to miss:

- **`/` and `*` don't round alike.** `/` rounds toward zero, and `*` on `QValue` rounds down. They differ on negative results that aren't exact: in Q8.8, -1/256 times 0.5 is -1/256, but -1/256 divided by 2 is 0.
- **Dividing by zero never wraps.** `QValue` wraps a quotient that doesn't fit, but for a zero divisor it gives the bound, as `Saturating` does.

### The two roundings of training

Rounding down pulls every result the same way, so a training step uses two other roundings: `mul_round_toward_zero` for momentum, so that it decays to 0, and `mul_round_nearest` for the step itself. Both are the same on either side of zero, and one spec says so for both:

```
symmetric extra n (pos m) = pos ((m + extra) / n)
symmetric extra n (negsuc m) = negative ((suc m + extra) / n)
```

`negsuc m` is the number -(*m* + 1), so the second line rounds the magnitude and puts the sign back. With `extra` 0 that rounds toward zero, and with half of the last place, to nearest.

The code does it without a branch. For rounding toward zero it adds `(product >> 63) & ((1 << FRAC) - 1)`, which is 2^`FRAC` - 1 for a negative product and 0 for any other, and then shifts. The proof has to show what that mask is, and that the shift then gives what the spec says.

### The fixed-point square root

`sqrt` on a Q value runs Newton's method on whole numbers: from a guess *x* for the root of *n*, the next guess is the mean of *x* and *n* / *x*. It starts from *n* and stops when the guess no longer falls. Three facts prove it, in `proofs/Newton.antt`:

- **It never goes below the root.** A mean of two numbers is at least their geometric mean, and here that is the root. This also holds with both divisions rounded down.
- **It stops at the root.** If the next guess isn't lower than *x*, then *x* is at most *n* / *x*, so *x*² is at most *n*.
- **It stops.** Each guess is lower than the one before.

The proof also shows that the root always fits the format, so narrowing it at the end never loses a bit. A comment in tinymind-rs's tests says otherwise about formats with one integer bit, such as Q1.15: that the root of a value near 1 doesn't fit, and wraps. It does fit: the root of the largest value, 32767, is 32767.

tinymind-rs has no Kani proof of this function. Its tests check every Q8.8 value and about 100,000 of Q16.16.

### Where the operators' contracts are

`+`, `-`, `*` and `/` come from the library traits `Add`, `Sub`, `Mul` and `Div`, and an impl can't add clauses to a trait. So the patch moves each operator's body to a private method, `sum`, `difference`, `product` or `ratio`, which has the contract, and the operator only calls it. It does the same for `sqrt`, with a method `root`. The method for `+` is:

```rust
#[total]
const fn sum(self, rhs: Self) -> Self
    ensures { result.field-0 ≡ wrapped $bits (self.field-0 +ℤ rhs.field-0) }
{
    Self(self.0.wrapping_add(rhs.0))
}
```

The operator itself has the same contract. Rattle's traits have a ghost member, `gives`, that says what an operator returns, and each Q format fills it in. So code that uses `+` on a generic value type can speak of it too.

### How they are proved

Rattle's default tactic proves every goal of the sums, `mul_int`, `div_int`, and `*` and `/` on `QValue`, with no lemma of ours. `/` on `Saturating` needs a short answer, which says that the clamped number is the exact quotient. The other products need bounds on powers of two, so that adding the half can't overflow, and lemmas about rounding and clamping, in `proofs/Rounding.antt`. Most of those are in a rule set that the tactic uses for the whole file, so that only the results on `Saturating` need an answer of their own. The private helpers that these functions call have contracts of their own, since a caller never sees its callee's body.

A contract needs a `.rt` file. `sync.sh` moves `qformat.rs` to `qformat.rt`, which starts with `#![dialect(Rust)]` and keeps its meaning, and `patches/qformat.rt.patch` adds the contracts. tinymind-rs is unchanged.

To check that the proofs have teeth, six functions were broken on purpose, such as a wrapping sum that saturates, a subtraction with its operands swapped, and a division that doesn't clamp. Rattle refused all six, in all four types, each on the goal that breaks. It had refused two broken versions of `mul_int` before that. Multiplication was broken in six more ways, such as a division in place of the shift, which rounds negative products the wrong way, a half that is one too small, and no clamp. Rattle refused each of those too. So it did seven more: four of the training roundings, such as a tie that goes the wrong way, and three of the square root, one of which could loop forever. And so it did six of `/`, such as a quotient that rounds down, one that is narrowed before the clamp, and a zero that isn't checked.

### Compared with Kani

tinymind-rs already has [Kani](https://github.com/model-checking/kani) proofs that these sums and products, those of training included, wrap and clamp as they should, for six formats. Rattle's cover every format at once, and its verdict reaches the machine code. For `Saturating::div_int`, the Kani proofs in `v0.4.8` only check that it never panics. Rattle's also proves its result. tinymind-rs has since gained a Kani proof of that result on `i16` storage. For `/`, Kani checks that it never panics, and Rattle proves the result.

## The square root

`sqrt_u64`, in `int8/tta/statistics.rs`, finds the integer square root of a `u64` one bit at a time, with no division. Layer norm and test-time adaptation use it. It is proved to return the exact floor of the root, for all 2⁶⁴ inputs, and never to panic or loop forever:

```rust
#[total]
pub(crate) fn sqrt_u64(mut x: u64) -> u64
    ensures { (result * result ≤ x) × (x < (result + 1) * (result + 1)) }
```

`×` is "and", so this says that the result's square is at most `x`, and that the next number's square is more than `x`. Until now, a unit test covered that, on every number below 5,000, the edges and 200,000 others, because, as its comment says, "a 64-bit functional proof does not finish in Kani". tinymind-rs's Kani proofs check that its callers stay in range, and leave the exact value to that test.

### The invariant

Unlike the fixed-point operations, this has loops, so the proof needs to say what stays true on each turn. At any point the code has found the high bits of the root. Call their value *p*, and the weight of the last bit tried *h*, a power of two. Then:

| Variable | Its value |
|---|---|
| `root` | *p* · *h* |
| `bit` | *h*² / 4 rounded down: the square of the next bit's weight, or 0 when none is left |
| `x` | The number less *p*² |

and the root lies from *p* up to, but not including, *p* + *h*. Each turn halves *h*. After the last, *h* is 1, so `root` is *p*, and it is the root. Since *p* + *h* never exceeds 2³², no sum overflows.

`proofs/Roots.antt` states this and proves each turn, once for a bit that is in the root and once for one that isn't. The default tactic does the rest: that the first loop shrinks `bit` as it should, that both loops end, that nothing overflows, and that the last `root` meets the contract.

It was broken on purpose too, in five ways: a comparison that misses perfect squares, a start that is too low for large numbers, a wrong shift, a result that is one too large, and an extra sum that overflows. Rattle refused each, as it did a contract that asks for too much.

## Exact integer math

The feature extraction and the audio front end have their own integer roots and quotients, since a small microcontroller has no fast way to divide 64-bit numbers. tinymind-rs's Kani proofs show that several of them never panic, `div_frac` with up to 4 fractional bits, and that `shift_round` is exact for shifts up to 30. What the others return was left to tests. Now it is proved, and also that each always ends and never panics:

| Function | What it returns |
|---|---|
| `isqrt32` | The root of a `u32`, rounded down, and what is left over |
| `isqrt64` | The root of a `u64`, rounded down, from the root of its high half and then two bits at a time |
| `round_sqrt_from_quarter` | The root of a quarter of a `u64`, rounded to nearest |
| `div_frac` | `num * 2^frac / den`, rounded down and cut to 64 bits, for a `den` from 1 to 2⁶³, and 0 for a `den` of 0 |
| `round_div_signed` | `num / den` rounded to nearest, halves up, also below zero, where twice `num` plus `den` fits 64 bits |
| `signal_sqrt32`, `signal_sqrt64` | The root rounded to nearest, or the greatest number allowed if the root is above it. That is 65,535, and 2³² − 1 for a `u64` of 2³² or more, as in TFLite Micro. |
| `shift_round`, `div_round` | A quotient rounded to nearest, halves away from zero: by a power of two below 2⁶⁴, or by any number above 0 |
| `rounded_divide` | The same in 32 bits, where `\|a\| + b / 2` fits an `i32` |

"Rounded to nearest" can be said without a root or a fraction. `root` is the nearest one to the root of `n / 4` if `n` lies between the squares of two odd numbers in a row:

```
NearestRoot n root = (0 < root → (2 * root - 1) * (2 * root - 1) ≤ n) × (n < (2 * root + 1) * (2 * root + 1))
```

Most of these reuse the [invariant of the first square root](#the-invariant). `isqrt64` needs another one, since the number is wider than the word that holds its root: at each turn, the root and the rest are right for the bits read so far, and the bits not read yet are still at the top of the low word. `div_frac` is long division, and its invariant is the one taught in school: what is divided so far is the quotient times the divisor, plus a remainder that is less than the divisor.

The proof of `rounded_divide` failed at first, for a good reason. Its documentation promises `round(a / b)` for every `b` above 0, but its sum saturates near the ends of an `i32`, so that `i32::MIN / 1` comes out as -2,147,483,647. Its two callers pass numbers that are far smaller, so no result of tinymind-rs is wrong. The contract says where the result is exact, and [the ledger](https://github.com/danmcleran/tinymind-rattle/tree/main/upstream) proposes to say the same in the documentation.

Fifteen breaks were refused, among them a tie that is missed, bits read from the wrong place, one turn too few, a remainder that is as large as the divisor, a negative quotient that isn't rounded down, a root that doesn't stop at the greatest number, and a sign that is dropped.

## The int8 dot product

Every int8 dense layer comes down to one sum: each weight times its input, less the input's zero point. `dot_with_zero_point`, in `int8.rs`, computes it for one row of weights, and is proved to return the exact sum, for vectors of up to 65,793 inputs:

```rust
pub(crate) fn dot_with_zero_point<const N: usize>(x: &[i8; N], w: &[i8; N], zero_point: i8) -> i32
    panics_only_if { 65793 < N }
    ensures { result ≡ specs.dot zero_point x.now w.now }
```

A term is at most 128 · 255 = 32,640 in size, so 65,793 of them can't pass 2³¹ - 1. Up to 0.4.12, tinymind-rs had no check of this. A comment said that overflow "needs vectors far longer than any layer here", and this proof put a number on it. Since 0.5.0 a larger layer doesn't compile. In this repository's copy the check runs when the function is called, since [Rattle has no constants that depend on a generic parameter]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks). So the contract says that it panics only for more inputs than that.

`dot_rows4` computes four rows at once, which is faster on larger cores. It is proved to give the four sums that `dots` in `tinymind/specs/Lib.antt` describes, each of them the row's exact dot product, wrapped to 32 bits, which up to that size changes nothing. So the fast form and the simple one agree. tinymind-rs has a Kani proof of that agreement for vectors of two; this one is for any length.

`dot` is five lines, and recurs on the two lists. The simple form uses `zip` and `fold`, whose contracts in Rattle's library say that the result is a fold over the list of pairs, so the proof is an induction on that list. The fast form is a loop, whose invariant says that each sum, with the dot product of what the vectors have left, is the whole. Both are in `proofs/Dots.antt`.

`panics_only_if` promises less than `#[total]`: it leaves out that the function ends, which the library doesn't promise of `fold`. So does `#[never_panics]`, which many contracts below have.

Four breaks were refused: a zero point that is added, a row that uses another's weights, two results swapped, and the bound of the second clause raised by one.

This is the sum. [The layer](#the-int8-dense-layer) that calls it and adds the bias is below.

## The int8 rescaling

An int8 layer's sum has 32 bits and its output has 8, so each sum is multiplied by a ratio of scales, moved by the output's zero point and clamped. `Requantizer::apply` does this in integers. The ratio is `multiplier` / 2³¹ / 2^`shift`, and the rounding is that of gemmlowp and TFLite. It is proved to compute this, for every sum and every requantizer, and never to panic:

```rust
#[total]
pub fn apply(&self, acc: i32) -> i8
    ensures { result ≡ specs.requantized self.now.multiplier self.now.shift self.now.zero_point self.now.qmin self.now.qmax acc }
```

`requantized` is in `tinymind/specs/Lib.antt`, in a few short definitions:

```
high_product a b = saturated 32 (rounded true 31 (a *ℤ b))
divided exponent n = cond (leb_ℤ exponent (pos 0)) n (nearest (min 31 (positive_part exponent)) n)
scaled_down shift n = cond (ltb_ℤ (pos 31) shift) (pos 0) (divided shift n)
rescaled_twice multiplier shift n =
    scaled_down shift (high_product (saturated 32 (n *ℤ pos (2 ^ negative_part shift))) multiplier)
```

`rounded` and `nearest` are the ones from the fixed-point products above. So the scheme, `rescaled_twice`, rounds twice, once with ties up and once with ties away from zero, and the contract says so. Two roundings aren't always the nearest: 3 times 1/8 is 0.375, and this scheme gives 1. That is what gemmlowp defines, and the proof is that tinymind does the same.

### One rounding for two

The code usually does it with one 64-bit sum and one shift, for a multiplier that isn't negative and a shift from 2 to 31. It adds 2^(30+*e*) + 2³⁰ to the product, less 2³¹ for a negative sum, and shifts by 31 + *e*. The proof shows why that is the same as rounding twice:

- 2³⁰ rounds the first division, and 2^(30+*e*) is 2^(*e*-1), half of the second divisor, seen through the first. Dividing by 2³¹ and then by 2^*e*, rounding down, is one division.
- Taking off 2³¹ takes 1 off that half, which turns a tie that would go up into one that goes down, away from zero, for negative numbers.
- A small negative sum can round to 0 in the first step. Then the second one gives 0 with either half, so the sign that the code took from the sum does no harm.

The layers prepare a requantizer once, as a `FastRequantizer`, with the zero point folded into the same sum. The contract of its `new` says what it holds, and that of `apply` that one prepared so gives `requantized` too. The zero point's share is at most 2²⁹ in the high word, and the proof needs a multiplier that isn't negative to fit the whole sum in 64 bits.

tinymind-rs's Kani proofs already show that these forms agree with each other, and that none panics. The contracts add what the number is, in terms of rounding and clamping, and the lemmas in `proofs/Rescaling.antt` say why.

A shift above 31 gives 0, since the product is less than half of 2³². Up to 0.5.0, tinymind-rs counted such a shift as 31, so the largest sums gave 1 or -1, and the contract said so. tinymind (C++) had moved to 0 by then. Comparing the two after the last round here turned that up, and 0.6.0 follows the C++.

### One rounding instead of two

TensorFlow Lite Micro rounds only once by default since December 16, 2026. That can give another number, so tinymind-rs leaves the choice to the program: `--cfg tinymind_single_rounding` makes the crate round once too, since 0.9.1. The definition for a shift from 1 to 31 is the exact product, rounded one time, ties up. For any other shift the two kinds are the same:

```
rescaled_once multiplier shift n =
    cond (leb_ℤ (pos 1) shift)
        (cond (leb_ℤ shift (pos 31)) (rounded true (31 + positive_part shift) (n *ℤ multiplier)) (rescaled_twice multiplier shift n))
        (rescaled_twice multiplier shift n)
```

**Everything is proved for both kinds.** The crate is built and proved twice: `//tinymind` without the flag and `//once:tinymind` with it. The two have the same specs and the same proofs, and their sources differ in one line, the value of `SINGLE_ROUNDING`. In the specs, `rescaled` stands for the kind that the crate is built for:

```
this_kind = int8-requantize-SINGLE_ROUNDING
rescaled = rescaled_as this_kind
```

So a layer's contract, like that of `Requantizer::apply` above, says that a build with the flag rounds once and one without it twice. The same goes for the ties of a [bilinear resize](#bilinear-resizing), and for the limit that `build_softmax` puts on its multiplier, 2³⁰ - 1 or 2³¹ - 1. The error bounds of the softmaxes hold for both kinds too. Few proofs had to change, since most never look inside `rescaled`.

The functions that rescale also take the kind as a parameter, `ONCE`, in tinymind-rs. Each gives `rescaled_once` with it and `rescaled_twice` without, in either build.

The unit tests pass in both builds. The integration tests run for two roundings only, since their expected values are for those. The smoke program gives the same output as rustc's build in both kinds, and 10 of its 113 lines differ between the kinds.

A crate built for the wrong kind would still meet its contracts, which follow the constant. What shows that `//once:tinymind` rounds once is that line, which `sync.sh` checks, and the comparison with rustc.

The lemmas are in [`Once.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Once.antt). In the functions with `ONCE`, eleven breaks were refused, among them half a step that is a whole one, a shift of 31 that rounds twice, the two kinds swapped, and half a step in the wrong word of an addition's input. A twelfth was refused only because it changed a name that the proof uses. In the crate built for one rounding, ten more were refused: eight places that round twice all the same, one after the other, a softmax limit that is too large, and that limit without a choice, though the last one only by a name.

### Breaks

In all, twelve breaks in the code for two roundings were refused. Among them were ties that round the wrong way, a shift of 32 that isn't cut off, a shift of 31 that is, the one product that saturates left alone, a negative sum treated as a positive one, the two clamps swapped, and a zero point that is one bit off.

## The int16 rescaling

The layers with 16-bit values add up in 64 bits, and `int16x8::Requantizer::apply` turns such a sum into an output. The definition is TFLite's: cut the multiplier to 15 fractional bits, multiply, and shift with one rounding, ties up.

```
scaled_16 multiplier shift sum =
    saturated 32 (rounded true (drop_16 shift) (clipped (negsuc 140737488355327) (pos 140737488355327) sum *ℤ reduced multiplier))
```

`drop_16` is 15 more than the shift, which is first kept from -14 to 47, and a sum is first kept within 47 bits and its sign, as the documentation says.

The code has four ways to compute it, and picks one by the size of the sum and the processor. All four are proved to give this result:

| Form | When | How |
|---|---|---|
| `scale` | Any sum | 64-bit product and shift |
| `scale` for a small sum | A sum that fits 32 bits | One 32×32→64 multiply |
| `FastRequantizer` | The same, with a shift from 1 to 17 | One multiply, and the result is the product's high word |
| `scale_split` | The same, on a processor with no 64-bit multiply | Two 16-bit halves, all in 32 bits |

So `apply` gives the same output whichever way it goes, for all 2⁶⁴ sums and every setting. For `scale_split`, a comment in tinymind-rs's Kani proofs says that "a symbolic equality proof ran past 25 minutes", and leaves it to a unit test and to tests on a device. The proof here takes the two halves apart by hand: to round down after dividing by 2¹⁶ and then by 2ᵏ is to round down once after dividing by 2¹⁶⁺ᵏ.

On x86-64 `apply` never takes `scale_split`, so that one is proved on its own, and the choice of a Cortex-M0+ isn't part of the proof of `apply`.

The int16 `QAdd` has a shortcut too. `FastAddInput` rescales one input with one rounding, where the reference has two, and it is proved to give the same for every input and setting that it accepts, including the case where it is only a shift. The loops that add the two inputs are proved [below](#int16-addition).

Twelve breaks were refused, among them a half that is twice too large or in the wrong place, a multiplier that is cut and not rounded, a tie that goes down, a lost carry between the halves, the wrong word of the product, and an exact shift that is one place off.

## The int8 dense layer

`QDense` is a whole fully connected layer: for each output it takes the dot product of the inputs with a row of weights, adds that output's bias, and rescales. Its `forward` is proved to do this for every output, for a layer of any size that tinymind-rs compiles:

```rust
pub fn forward(&self, input: &[i8; IN]) -> [i8; OUT]
    ensures {
        specs.Each
            (λ output row made. made ≡ specs.requantized
                self.now.requantizer.multiplier self.now.requantizer.shift self.now.requantizer.zero_point
                self.now.requantizer.qmin self.now.requantizer.qmax
                (specs.total self.now.input_zero_point input.now self.now.biases output row))
            0 self.now.weights.now result
    }
    panics_only_if { 65793 < IN }
```

`Each` goes through the rows of weights and the outputs together, counting from 0, and says that there are as many of one as of the other and what holds of each pair. `requantized` is the rescaling above, and `total` is the sum before it:

```
total zero_point inputs biases output weights = saturated 32 (bias_at biases output +ℤ dot zero_point inputs weights)
```

`bias_at` is 0 for a layer without biases. A bias near the end of its range can take the sum past 32 bits. The sum is then held at the end of the range, and the contract says so. Up to tinymind-rs 0.4.12 it wrapped, and an output that should have been the largest could come out as the smallest.

`QDensePerChannel` has a requantizer for each output, as TFLite's per-channel layers do. Its contract is the same, but that each output is rescaled by its own requantizer.

### Four rows at a time, then the rest

The code works through four rows at a time and then does the rows that are left one by one, with a counter for the bias of each output. Both ways are proved, so the contract also covers the source of a build that turns the four rows off, as tinymind-rs does for the Cortex-M0+. The mistakes to rule out are those of bookkeeping: a row skipped at the seam between the loops, a bias one place off, an output written to the wrong place.

The outputs are written through mutable slices that are cut into blocks, and the proof has to say what the whole array holds in the end, while the blocks are still being filled. The invariant does it backwards. It says that *if* the outputs that are left come out right, then all do. At the start that is trivial, since all are left. Each turn does four, or one, and passes on a smaller "if". At the end none are left, so all are right. This is in `proofs/Dense.antt` and `proofs/Invariants.antt`.

### One choice of rounding, made once

`forward` looks at its requantizer once and then runs the loop with either the short form, which rounds once, or the general one. The per-channel layer takes the short form only if `all` of its requantizers allow it. The proof uses the contracts of both forms, and what `all` returned for each requantizer. tinymind-rs has Kani proofs that the two forms agree for a requantizer, and that four rows give the same as one, in a layer of 16 inputs and 5 outputs. This one is for layers of any size up to that limit, and says what the outputs are.

Its loops had to be written another way for this: see [What Rattle needed]({{ site.baseurl }}/what-rattle-needed#hand-patches). They do the same work in the same order.

Eight breaks were refused: a bias one place off, a counter that doesn't advance, two rows swapped, the last rows left out, a bias left out, the short form for every requantizer, `any` in place of `all`, and the first requantizer for every output.

### The same with 16-bit inputs

`int16x8::QDense` and `int16x8::QDensePerChannel` take 16-bit inputs, 8-bit weights and 64-bit biases. Their contracts are the same but for the widths: every output is the dot product plus its bias, added exactly, and then rescaled as [above](#the-int16-rescaling). They hold for layers of any size. The definition, `added_64`, also says what happens to a sum of products beyond 2⁶¹, which takes more than 2³⁸ inputs: there it may wrap.

Since 0.5.0 the code adds in 64 bits first and goes back over the outputs whose bias is beyond 2⁶². For those, no real layer's products can change the output, so the bias alone gives it. The proof shows that too.

The code adds up 255 products at a time in 32 bits, and those sums in 64. That is meant to change nothing: a product is at most 128 × 65535 in size, so 255 of them stay just below 2³¹. The proof shows this, for `dot32`, and then that the pieces add up to the whole, for `dot`. With 257 at a time it would be wrong, and is refused.

`Requantizer32`, which rescales the 32-bit sums of the int16 addition, is proved to be the [int8 rescaling](#the-int8-rescaling) with 16-bit bounds, for every input and setting. It also limits its value to ±2³⁰ before it adds the zero point, and the proof shows that this never changes the output.

Nine breaks were refused, among them a zero point left out, a limit that is far too low, a sum in place of a product, inputs and weights cut into pieces of different lengths, another output's bias, and a bias left out. For some of them the proof had to be changed along with the code, so that it is the mistake that is refused, and not a name or a number that the proof repeats. With 257 products at a time, Rattle gives the sum that breaks it: exactly 2³¹.

## Int8 addition, subtraction and multiplication

`QAdd` adds two int8 tensors that have different scales. Each input is rescaled to a common scale, the two are added, and the sum is rescaled to the output's scale. The code has three ways to do it:

- **One rounding per input.** The reference rounds twice when it rescales an input. `FastAddInput` prepares a layer's settings so that a single 64-bit sum and shift give the same number. Layers use this way unless a setting of an input or of the output is out of the ordinary, such as a negative multiplier.
- **Directly**, with both roundings, for up to 255 elements.
- **Tables.** From 256 elements up, it first computes what every possible `i8` becomes, in two tables, and then only looks numbers up.

The last two are what is left for the other settings. They are also all that processors without 32-bit atomics use.

The contract doesn't mention any of this. Whichever path runs, element by element, the output is

```
requantized … (saturated 32 (add_input … x + add_input … y))
```

for tensors of one, two or three dimensions, of any size, and for every setting of the layer. `add_input` is the difference from the zero point, scaled up with saturation and then rescaled. So a layer gives the same numbers when it grows past 256 elements, and also when an input or the output can't take the faster form that is prepared once.

For the single rounding, the proof shows that `FastAddInput::new` accepts only settings where the doubled input stays within ±2³⁰, for all 256 inputs. Then nothing in `apply` overflows, and the two roundings fall together.

The proof follows the tables from where they are filled to where they are read. Entry `i` is the value for the `i8` whose byte is `i`, and an `i8` that is turned into a byte and back is the same `i8`.

`QAdd::forward` checks nothing about lengths, so the contract asks for three tensors with equally many elements. The arrays' types ensure that for a caller.

Six breaks were refused: a difference instead of a sum on the direct path, a second table filled from the first input's settings, tables filled with the wrong numbers, the two inputs swapped in the lookup, a scaling left out, and the other input's shift.

For the single rounding, which came with 0.6.1, 19 more were refused, among them a check that lets the inputs be four times too large, an input that isn't doubled, a nudge that is off for negative values, and the second input's value from the first input's form. So were two false contracts.

### Subtraction, multiplication and broadcasting

`QMul` has a loop of its own, and `QAdd` and `QSub` share theirs, in all their forms. Such a loop takes any iterator over an output slot and its two inputs. Its contract speaks of whatever iterator it gets: the iterator is used up, and each slot that it lent ends as the layer's function of the two inputs beside it. Each layer's result follows from what its own iterator lends.

| Function | What it is proved to give for each element |
|---|---|
| `QSub::forward` and its two in-place forms | the rescaled difference, limited to 32 bits before the last rescaling |
| `QMul::forward` and its two in-place forms | the product of the differences from the zero points, rescaled |
| `QAdd`'s two in-place forms | what `QAdd::forward` gives |
| `QAddBroadcast`, `QSubBroadcast`, `QMulBroadcast`, both forms | the same with `b[i % n]`, where `n` is the size of `b` |

The in-place forms are proved to use the element that was there before the write. `QSubBroadcast` can subtract in either order, and the contract covers both. The broadcasting contracts ask that `b` isn't empty, which the layers check at compile time in tinymind-rs.

Nine more breaks were refused, among them an input used twice, inputs swapped in an in-place form, the two tables swapped, a second table that is off by one, zero points or shifts of the two inputs mixed up, and a `QSubBroadcast` that ignores its order.

`QPositionalEncoding1D`, in `int8/embedding.rs`, adds a table of positions to a sequence. `forward` is proved to give the int8 addition above, of each value and the table's entry at the same place, for any length and width. A false contract that swaps the two inputs was refused. That the table holds a sinusoid, or any other encoding, is up to whoever makes it.

## Uncertainty scores

A classifier can also say how sure it is, so that a device can abstain. `int8/uncertainty.rs` computes such scores from a layer's outputs, collects them in a histogram, and picks a threshold from it.

| Function | What it is proved to do |
|---|---|
| `max_prob_uncertainty` | Give the largest possible value less the greatest probability, and the index of the first greatest one |
| `margin_uncertainty` | Give the largest possible score less the gap between the two greatest logits, and the index of the first greatest one. A single logit, or none, gives a score and an index of 0 |
| `QScoreHistogram::add` | Add one to the score's bin, where the last bin takes every larger score. The total stays the sum of the bins, also when a bin is full and the score is dropped |
| `QScoreHistogram::conformal_threshold` | Give the first bin at which the running count reaches the number of scores that is needed |

The two scores hold for `i8` and `i16` values and for any number of classes. The number of scores that is needed is `(total + 1) * (65536 - alpha) / 65536`, rounded up, which is the usual rule of split conformal prediction. If it's more than there are, the threshold is past every bin. The proof is about this rule being computed as it is written. That the rule bounds the rate of false alarms is a theorem of statistics, which isn't proved here.

### Uncertainty over time

A model that sees a stream can also compare its answer with the ones just before. `QTemporalUncertainty` keeps the last four passes, and scores a new one against those that are 1, 2 and 4 steps back, weighted 4, 2 and 1. The definitions are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt) and the lemmas in [`Masses.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Masses.antt).

| Function | What it is proved to do |
|---|---|
| `log2_q16` | Give the exact interpolation between two entries of its table, rounded to nearest, for all 2⁶⁴ inputs |
| `sigmoid_q16` | The same for the logistic function. The result is at most 1 |
| `normalize_masses` | Give each class its share of the total, rounded as the code says, and return the sum of the shares |
| `entropy_q16`, `jensen_shannon_q16` | Give what short definitions give, with `log2_q16` as the logarithm |
| `cosine_drift_q16` | The same for one less the cosine of two feature vectors, halved. The result is at most 1 |
| `QStreamingQuantile::update` | Move the estimate by its step up or down, within 0 and its ceiling |
| `QTemporalUncertainty::observe` | Give the predicted class, which is the first most probable one, and the four scores: disagreement, flips and drift as means over the lags that are held, and the confidence term. Store the pass in the place of the oldest, and change no setting |
| `QTemporalUncertainty::score` | Give the logistic function of the weighted scores plus the bias, as a number from 0 to 255 |

One clause of `observe` has a condition. Where the caller gives no confidence, the doubt comes from the probabilities, and the contract covers it if their masses add up to less than 2⁴⁷. Going past that takes more than 2³¹ classes, and the crate refuses more than 65,536.

**There are at most 65,536 classes.** The class of an earlier pass is kept in 16 bits and compared with the whole index. Up to 0.6.3 any number compiled, and a class above 65,535 never counted as the same. Now `new` refuses more, and it is proved that 16 bits then hold every class, so the class that is stored is the one that was predicted.

Nineteen breaks were refused, among them a sum that isn't rounded, a lag that is one off, a ring of three passes, a tie that goes to the last class, a flip counted where there is none, and an estimate that goes up on an equal score. So were two false contracts: a drift of at most a half, and the doubt without its condition.

`log2_q16` and `sigmoid_q16` are [close to the true logarithm and logistic function](#the-other-tables-and-what-is-computed-from-them). Not proved: how close the scores built from them are to the exact ones, or that the scores tell a wrong answer from a right one.

## Two more layers and a cache

`QMinMaxBroadcast` and `QPRelu` repeat their second input as the broadcasting addition does. Each element is proved to be the greater or the smaller of the two, or the input rescaled on its own side of the zero point, with its channel's slope below it. `QSoftmaxKvCache::append` is proved to put the new key and the new value after the ones that were there and to leave those as they are, and to change nothing when the cache is full.

Twelve breaks were refused in these functions, among them a tie that goes to the last class, a second-greatest logit that is forgotten, a score past the last bin, a threshold rounded down, one score too few, a key stored in place of a value, and a cache that doesn't count its new row. One of them was first refused only because a step of the proof no longer fit the code. With a step that fits both, it is refused at the index that is wrong.

## Concatenation and padding

`int8/compose.rs` joins feature maps by their channels and pads them. The proofs hold for maps of any size.

| Function | What it is proved to do |
|---|---|
| `QConcat::forward` | Every pixel of the output is the first input's pixel, rescaled by the first rescaler, followed by the second input's, rescaled by the second |
| `QConcatSlice::forward` | The channels from `OFFSET` on become the input's, and every other channel stays as it was |
| `QConcatSliceRequantized::forward` | The same, with the input rescaled |
| `QPad2D::forward` | The pixel at row `r` and column `c` is the input's at `r - PT` and `c - PL`, or all pad values where the input has none |
| `QPad2D::forward_channels` | The same, with the channels shifted by `PCF` and pad values around them |

## The abstention gate and two training helpers

`QAbstentionGate::abstain` answers whether the score is above the threshold, and tracks how often it says so. `new` gives a gate exactly if the rate and its shift are in range, and otherwise an error that names the first one that isn't. Then the rate stays between 0 and 65536, which stands for 1, and the update can't overflow. Each update also moves the rate: it goes up after an abstention unless it is 65536, and down otherwise unless it is 0.

`ScheduledSampling::select_input` gives the prediction once the schedule has ended. Before that, it draws a number once, and gives the true value exactly if the draw modulo 1000 is below the share of steps that are left, in thousandths. The share is exact, rounded down, for a schedule of any length. Where 1000 times the steps that are left doesn't fit in a `usize`, the code works the share out one bit at a time, and that is proved to give the same. `step` never goes past the end.

`EarlyStopping::should_stop` either records a new best error, resets its counter and goes on, or keeps the best error, counts one more check without going past `u32::MAX`, and says to stop exactly if the counter has reached the patience. The first check never stops. The contract doesn't say which of the two happens, because it holds for every number type, and Rust doesn't promise what a type's `<` does. A version that compares the wrong way around would pass.

Twelve breaks were refused in the functions of this section and the last, among them the two inputs swapped, a slice put one place off, the top padding taken for the left, zeros in place of the pad value, a rate that is rounded down, and a training stop that comes one check late. The padding that was mixed up was first refused only because the proof names the left padding. With a proof that follows the change, it is refused at the pixel that is wrong.

## Checksums and packed weights

A model's weights can come from a separate file, with a checksum, and they can be packed: two 4-bit numbers per byte, or indices of 1 to 7 bits into a table. If one bit is read from the wrong place, the network still runs, and gives wrong answers.

**The CRC-32.** The definition takes one bit at a time, and the code takes four, with a table of 16 entries:

```
crc_bit c = cond (eqb (c % 2) 1) (bit_xor (c / 2) 3988292384) (c / 2)
```

`crc32` and `crc32_update` are proved to give what the definition gives, for data of any length and any starting value. tinymind-rs's Kani proof shows it for two bytes. The proof has two parts. A step takes the exclusive or of two states to the exclusive or of the results, so four steps can be done separately on the high bits, which are only shifted, and on the low four bits. And each of the 16 entries is what four steps make of its index, which the checker computes.

**The rest:**

| Function | What it is proved to do |
|---|---|
| `le16`, `le32` | Read 2 or 4 bytes as a number, lowest byte first, and give `None` exactly when they aren't all there |
| `unpack_int4` | Give element `k` as a number from -8 to 7: the low half of byte `k / 2` for an even `k`, the high half for an odd one. `None` exactly past the end |
| `pack_int4` | Pack two numbers per byte. Every number from -8 to 7 comes back when it is unpacked, for any count |
| `palette_index` | Give the `k`-th group of bits, highest bit first, also where it crosses from one byte to the next |
| `pack_palette_indices` | Pack indices of 1 to 7 bits without gaps. Each one comes back when it is unpacked, for any count whose bits fit a machine word, cut to its number of bits. It is proved bit by bit: the packed stream has the indices' bits, in order |
| `QDenseInt4::forward` | Give each output from the exact sum over that row's packed weights plus its bias, limited to 32 bits and rescaled, for any size and also where a row starts in the middle of a byte |

A machine's word can have 32 or 64 bits here, and these contracts hold for both. That matters for `palette_index`: it gives `None` if the number of bits in the data doesn't fit a word, which on a 32-bit processor is at 512 MiB, and the contract says so.

All of these are proved to return, and [never to panic](#which-functions-never-panic) for the sizes that compile. tinymind-rs's Kani proofs cover that for small layers.

Twelve breaks were refused, among them one wrong bit in one table entry, two swapped bytes, a lost sign, swapped halves of a byte, a row that starts one element too far, and a second byte that is left out. The wrong table entry was tried with the same change in the proof's own copy of the table, and then the entry's own computation refuses it.

## The inverse square root

Layer norm divides by a standard deviation, and does it by multiplying with `1 / sqrt(x)`, as a number with 30 fractional bits. `inv_sqrt_q30` is proved for all 2³² inputs:

```rust
#[total]
pub fn inv_sqrt_q30(x: u32) -> u32
    ensures of_zero { x ≡ 0 → result ≡ 2147483647 }
    ensures of_root { (root : ℕ) → specs.IsRoot (x * 2 ^ 28) (pos root) → ¬ (x ≡ 0) → result ≡ min 2147483647 (2 ^ 44 / root) }
    ensures not_low { result < 2147483647 → 2 ^ 60 < (result + 1) * (result + 1) * x }
```

The second clause is the formula, with an exact root rounded down. The third says what the formula is worth: `result + 1` is above 2³⁰/√*x*, so the result is never below the true value rounded down. It can be above it, since the root in the divisor is rounded down. The contract doesn't say by how much.

The proof uses the contract of `sqrt_u64` [above](#the-square-root), and two lemmas in `proofs/InverseRoots.antt`: that a number has one root, rounded down, and the bound. Two breaks were refused, a dividend that is half as large and a root of half as much.

[Layer norm](#layer-norm) rests on it.

## Weight files

`int8/weight_blob.rs` reads a model's weights from a file: a header of 32 bytes, then the numbers. A damaged file, or one for another model, must be refused, and nothing may be read past its end.

- **The header.** `check_weight_blob` is proved to give what `checked_blob` in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt) gives, for any bytes: the header if everything fits, or else the first error in the order of the checks: size, magic number, the header's checksum, version, layout, the payload's size, and the payload's checksum.
`i32_array`, `i16_array` and `u8_array` are proved to give an array exactly if all its numbers lie inside of the payload, and then the little-endian numbers at their places. There is one exception: asked for no bytes at a place past the end, `u8_array` gives `None`. `read_i32` and `read_i8` give a number only if it is in range.
- **The rescaling settings.** `requantizer_array` gives the settings exactly if the bytes are there and every setting is one that the rescaling is defined for: a multiplier that isn't negative, a shift from -31 to 31, and limits in the right order.

`blob_from_bytes`, which turns unsigned bytes into signed ones, is proved to keep their bits.

Nine breaks were refused, among them an older version that is let through, the checksum of the header in place of the payload's, a wrong step between numbers, a shift of 32, and bytes that are missing but not reported. So was a false contract, that the last setting needs its unused twelfth byte.

The names of the errors are proved too. `read_f32` has [its own section](#the-same-through-floating-point). The lemmas are in [`Files.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Files.antt).

## Convolution

`QConv2D::forward` and `QConv2DPerChannel::forward` are proved, whatever the size of the input and the kernel, the number of channels and filters, the strides and the padding. Every output is the filter's bias plus the products of the window's inputs, less the zero point, with its weights, limited to 32 bits and [rescaled](#the-int8-rescaling). The specification says it in a few lines:

```
row_products zero_point channels rows top left row column (tap ∷ taps) =
    dot zero_point (padded_pixel (replicate channels zero_point) rows top left row column) tap
        +ℤ row_products zero_point channels rows top left row (suc column) taps

window_sum zero_point channels rows top left row column (taps ∷ filter) =
    row_products zero_point channels rows top left row column taps
        +ℤ window_sum zero_point channels rows top left (suc row) column filter
```

`padded_pixel` is the input's pixel at a padded position, or a pixel of zero points in the padding.

The code doesn't work that way, and it has two paths. With two or more input channels, for each output row it widens the input rows that the kernel covers to 16 bits, with the zero point taken off, and notes which of them exist. It widens each filter's weights too. A window that lies within the input's columns then takes one dot product of a whole run of values per row. A window that reaches into the padding takes one of the part that lies inside.

A run is added eight products at a time, and then what is left, two at a time. `dot16_blocks` takes the number of blocks as an argument, so that the compiler can't see it. A number that is too small would lose products without a word, so its contract asks for one that is large enough, and for rows of equal length, and the proof shows that both hold at each call. Rows of fewer than eight values go without blocks, and pixel by pixel in the padding, as all rows do on processors without 32-bit atomics.

The proof shows that all of this gives the same sums, that each filter writes only its own outputs, and that all of them are written.

The requantizers come from an iterator of any type. The contracts of the two inner functions, `conv2d_band` and `conv2d_gather`, ask of it only that a clone is the same as the original, and that it hands out a known item at each step. The two layers show that for `repeat` and for a slice's iterator.

Layers with a single input channel take the other path. It copies each window into an array, with the zero point in the padding, and runs the filters over it in pairs. The zero point comes off the bias beforehand, times the sum of the filter's weights, so the products are of the inputs as they are. The proof shows that this folding, in 32-bit arithmetic that wraps, gives the exact sum, that both filters of a pair get their own sum, bias and requantizer, and that an odd last filter gets its output too.

A bias so large that a sum could leave 32 bits is rare. The code finds such a filter after the loops and computes its outputs once more, with the sum held at the end of the range. The proof covers that second pass, and that no other filter needs it.

The filter's weights reach their sum through three calls of `flatten`. Rattle's library specifies `flatten` but has no lemmas about it, so `proofs/Flatten.antt` proves the one that is needed: it yields the items of the rows in order, and then ends.

The [depthwise](#depthwise-convolution) and [pointwise](#pointwise-convolution) layers follow.

Eleven breaks were refused, among them one product used twice, strides or paddings taken for each other, a window that is one column off, a zero point that is added, negated weights, and the first filter's bias for all. On the path for one channel, twelve more were refused, among them padding with 0 in place of the zero point, a tap's row and column swapped, a filter that takes the other's sum, bias or requantizer, and a zero point that is folded in with the wrong sign.

For the sums in blocks, 19 more were refused, among them blocks that are skipped or start one value late, one block too few, a product that counts twice, taps that are skipped on the wrong side, and a window in the padding that runs past the row. So were four false contracts, one of which allowed too few blocks.

### Depthwise convolution

`QDepthwiseConv2D::forward` is proved for the same range of sizes. Each output channel has a filter of its own, which reads only the input channel of the same number: the output is the channel's bias plus the products of that channel's inputs in the window, less the zero point, with the filter's weights, limited to 32 bits and rescaled with the channel's own requantizer.

The code picks one of three ways to add up a window:

- If the window lies within the input and the layer has a single output pixel, it takes the zero point off each input.
- If the window lies within the input and the layer has more outputs, it adds up the inputs as they are, from a bias that has the zero point folded in.
- If the window reaches into the padding, it goes tap by tap and skips the padded ones.

All three are proved to give the same sum. A fourth arm of the `match` is for a window that sticks out of the input of a layer without padding. A comment in tinymind-rs says that it is unreachable, and the proof confirms it: `forward` checks the output size first, and `window_fits` is proved to accept only sizes for which every window lies within the padded input.

The layer's code is the same as in tinymind-rs but for one word: the size check is a `const` block there, which the compiler evaluates, and [a plain block here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks). The rest of the patch to these functions is contracts.

Thirteen breaks were refused, among them a zero point that is added, a path that starts from the wrong form of the bias, strides or paddings taken for each other, a tap's row and column swapped, a bias that is one channel off, an output written to the wrong channel, a forgotten right padding, and a size check that accepts one output too many.

### Pointwise convolution

`QPointwiseConv2D::forward` and `QPointwiseConv2DPerChannel::forward` are proved for every size that they accept. Such a layer puts each pixel through the same dense layer, and that is what the contract says: every pixel of the output is what [the int8 dense layer](#the-int8-dense-layer) gives for the same pixel of the input. The definition is the same one, so there is no second formula that could differ.

The code has several ways to get there, and the proof covers them all:

- For an image of one pixel, it takes the zero point off the inputs once and runs four filters at a time, then the rest one by one. With fewer than 32 channels it goes filter by filter.
- For more pixels and fewer than 32 channels, it takes one filter at a time over the whole image, from a bias that has the zero point folded in, and two pixels at a time.
- From 32 channels on, it takes two filters and two pixels at a time, with an odd last pixel and an odd last filter on their own. A pair needs both requantizers in their prepared form. If one has none, the two filters run one after the other.

Each filter writes one channel of every pixel and leaves the others as they were. That is part of the proof, since the filters that come later rely on it.

This layer needed more changes to its loops than the others. They are listed [here]({{ site.baseurl }}/what-rattle-needed#hand-patches). The size check is [a plain block]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks) too.

Fourteen breaks were refused, among them the sum of one pixel used for the other, the weights, biases or requantizers of a pair of filters taken for each other, a pair written to swapped channels, a zero point that is added or isn't folded in, a bias left out for an odd last pixel, and filters that are miscounted after a pass over four.

## Layer norm

`QLayerNorm1D::forward` normalizes each row of its input. For every number of rows, and rows of 1 to 2³¹ − 1 items, each row of the output is proved to be what these steps give:

1. The mean of the row, rounded to the nearest, with ties away from zero.
2. The variance about that rounded mean, rounded too. The code also limits it to 2³¹ − 1, and so does the contract.
3. The inverse square root of the variance plus `epsilon_q`, by the contract [above](#the-inverse-square-root). A sum below zero counts as zero.
4. For each item: its difference from the mean times that inverse, without the lowest 16 bits, times the item's `gamma`, limited to 32 bits, [rescaled](#the-int8-rescaling), plus the item's `beta` and the zero point, clamped to the layer's range.

The code converts to `i32` twice on the way, for the mean and for the product without its 16 bits. The proof shows that neither conversion loses anything. The two additions at the end are each held within 32 bits, and the contract says so.

What it doesn't say is how close this comes to a layer norm in real numbers.

Ten breaks were refused, among them a sum that starts at one, a variance that isn't rounded or is taken about zero, a bit more kept, a limit that is one too high, a `beta` left out, and a row of zeros in place of the input's.

## Small int8 steps

These are short, and Rattle's default tactic proves them all without help:

| Function | Proved result |
|---|---|
| `qrelu` | The larger of the input and the zero point |
| `qrelu6` | The input, clamped from the zero point to the code of 6 |
| `lut_index`, `apply_lut` | The table's entry at the input plus 128, which is always in the table |
| `rounded_divide`, for average pooling | The mean, rounded to nearest with ties away from zero, for a divisor above zero, if adding half of the divisor stays within 32 bits |
| `saturate`, `saturate_low_first`, for average pooling | The value, clamped to the layer's range; for the second, if that range isn't empty |
| `pool_window`, for [padded pooling](#with-padding) | The rows, or columns, of the input that lie under an output |

Five breaks were refused. The [pooling layers](#pooling) use the last three.

## Batch normalization

`QBatchNorm1D` and `QBatchNorm2D` are proved whole, for tensors of any size. Each value has the input's zero point taken off, is rescaled by its channel's ratio, is moved by its channel's offset and the output's zero point, and is clamped. Here is the first of the two:

```rust
pub fn forward<const L: usize>(&self, input: &[[i8; C]; L], output: &mut [[i8; C]; L])
    ensures {
        specs.Each
            (λ _ row made. specs.Each
                (λ channel x y. (p : _) → specs.At self.now.params.now channel p
                    → y ≡ specs.normalized p.multiplier p.shift p.bias_addend
                        self.now.input_zero_point self.now.output_zero_point self.now.qmin self.now.qmax x)
                0 row made)
            0 input.now output.new
    }
    panics_only_if { ¬ ((0 < C) × (0 < L)) }
```

`Each` is the one of the dense layer, here one inside the other: every row, and in it every channel, with that channel's parameters. `normalized` is the rescaling above, then the two offsets, the sum held within 32 bits after each, then the clamp. The 2D form has one more `Each` around it. The last clause says that nothing but an empty tensor makes it panic, which tinymind-rs refuses at compile time.

As for the dense layer, the invariants say that if what is left comes out right, then all does. The loops had to name the output first: see [What Rattle needed]({{ site.baseurl }}/what-rattle-needed#hand-patches).

Four breaks were refused: a zero point that is added, an offset left out, the two limits swapped, and an upper limit that isn't checked.

`QPRelu`, a ReLU with a learned slope below zero, has a contract on the step for one value: at or above the zero point it is rescaled by one ratio, and below it is multiplied by the slope first and rescaled by the other. The product always fits in 32 bits. Two breaks were refused. The loop over the tensor is proved [with the broadcasting layers](#two-more-layers-and-a-cache).

## Pooling

The three int8 pooling layers are proved for maps, windows and strides of any size: `QMaxPool2D` and `QAvgPool2D`, with and without padding, and `QGlobalAvgPool2D`. This is the average without padding:

```rust
ensures unpadded {
    PT + PB + PL + PR ≡ 0 → PH * PW < 281474976710656 → specs.Every
        (λ oh row. specs.Every
            (λ ow pixel. specs.Every
                (λ channel made. made ≡ specs.clipped self.now.qmin self.now.qmax (specs.symmetric (PH * PW / 2) (PH * PW)
                    (specs.sum_over PH (λ kh. specs.sum_over PW (λ kw.
                        specs.value (pos 0) input.now (oh * SH + kh) (ow * SW + kw) channel)))))
                0 pixel)
            0 row)
        0 output.new
}
```

So every output, at its row, column and channel, is the sum over its window, divided by the window's size, rounded to nearest with ties away from zero, and clamped. `sum_over` adds up the first so many terms, and `value` is what the map has at a row, a column and a channel. The contract of the maximum is the same with `most_over`, and needs no bound. The global average sums over the whole map.

The bound is 2⁴⁸, about 281 trillion pixels, far more than any model has. The code adds up in 32 bits where the sum surely fits, which is up to 16,711,935 pixels, and [in 64 bits past that](#averages-of-any-size).

`value` gives 0 for a place that is outside of the map, or -128 in the maximum, because the code skips one. In a layer whose sizes fit, which tinymind-rs checks at compile time, there is none. The windowed layers [never panic](#which-functions-never-panic) if their sizes fit. The global one panics only for an empty map.

Each layer is five loops, one inside the other, or three. Once the invariants were right, Rattle's default tactic did nearly all of the steps. What is left, in `proofs/Pooling.antt`, is that the sum doesn't overflow, and that a missing place adds nothing.

### With padding

With padding, the code runs another function, which cuts each window to what lies in the input. The contract says the same with lists:

```rust
made ≡ specs.map_max channel (specs.cut
    (specs.pool_first oh SH PT) (specs.pool_last oh SH PT PH H)
    (specs.pool_first ow SW PL) (specs.pool_last ow SW PL PW W) input.now)
```

`cut` takes the rows from the first bound up to the second, and the same of each row's columns. `pool_first` is where the window starts, less the padding, or 0, and `pool_last` where it ends, or the size of the input if that comes first. So the padding never counts, as in TFLite's SAME pooling.

The average has the sum over the same part of the input, divided by the number of pixels in it, not by the size of the window. It has the bound above, and needs a range that isn't empty: with `qmin` above `qmax` the padded form gives `qmin` where the other gives `qmax`, as tinymind-rs says in a comment.

**Every window has at least one pixel**, which the size check is there for. The contracts of the four windowed pools, for `i8` and `i16`, say so for rows and for columns:

```rust
ensures occupied { specs.Occupied H PH SH PT OH × specs.Occupied W PW SW PL OW }
```

`Occupied` says that each window starts before it ends, once both are held within the input. For 0.8.0 the proof was refused, and rightly so: with padding, its size check accepts an input of 0 rows, where no window has a pixel. The port then gives -128 for the maximum and 0 for the average, and tinymind (C++) read outside of the input ([tinymind #473](https://github.com/danmcleran/tinymind/issues/473)). No real model has such a layer. Since then both refuse it, and `Occupied` needs no condition. A size check that forgets the padding below the input was refused too, and so were three more changes: a check without the columns, one that reads the rows for the columns, and a condition for not panicking that allows an empty input.

### The same with 16-bit values

The three int16 pools, `int16x8::QMaxPool2D`, `QAvgPool2D` and `QGlobalAvgPool2D`, are proved in the same way, for any size, with and without padding. The code is as in tinymind-rs, but for its [`const` blocks]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks). Here one function has both cases:

- **The average** has one contract, the one with `cut` above. Without padding the code divides by the window's area, and with padding by the number of pixels it found. The proof shows that without padding the two are equal, which follows from the size check.
- **The maximum** is over all places of the window, where a place in the padding counts as -32768, the least value there is.
- **The bound** on the averages is 2⁴⁸ pixels, as for int8. 16-bit values fill a 32-bit sum sooner, so here the 64-bit one takes over past 65,535 pixels. A window of 255 by 257 is the largest that adds up in 32 bits.

As above, the windowed average asks for a range that isn't empty.

Ten breaks were refused: padding on the right forgotten, an area of height by height or width by width, the padding of the bottom used for the top, one column too few in the count, a low bound used for the high one, the bounds swapped, a maximum that starts from 0, a minimum in its place, and the strides swapped.

Eleven breaks of the padded forms were refused: a maximum that starts at 0, a minimum in its place, strides, extents or paddings taken for each other, the bounds of the rows used for the columns, a window one row too long, a padding left out, a sum that starts at 1, a wrong count of pixels, and the two limits swapped.

### Averages of any size

Up to tinymind-rs 0.4.8, the averages added up in 32 bits whatever the size, and nothing checked that the sum fits. The proofs didn't go through without a bound on the size, and the bound turned out to be a mistake in tinymind-rs, the first that a proof has found there. Past it, the sum wrapped silently. Version 0.4.8 gives these averages:

| Map | Every value | `int16x8::QGlobalAvgPool2D` gives |
|---|---|---|
| 255 × 257 | -32768 | -32768 |
| 256 × 256 | -32768 | **32767** |
| 300 × 300 | 32767 | **-14955** |
| 512 × 512 | 10000 | **-6384** |

tinymind (C++) had the same mistake. Both are fixed: tinymind-rs in 0.4.9, and tinymind (C++) after its version 28.0. A window or map that could overflow the 32-bit sum is now added up and divided in 64 bits, and the size decides it at compile time.

So the contracts no longer stop at 65,535 or 16,711,935 pixels. Two functions carry the proof:

- **`averages_in_32_bits`** says yes only if the pixels that a window can hold are within the limit, and no only if they aren't, for sizes whose product doesn't fit in 64 bits too.
- **`wide_mean`** gives the exact sum of one channel over the window, divided by the number of its pixels and rounded, if the sum fits in 64 bits. It is generic over the type of the values, so its contract holds for any type and any way in which that type turns into an `i64`.

Each average then has two paths, and both are proved to give what the one contract says. Past 2⁴⁸ pixels, a sum of 16-bit values may no longer fit in 64 bits.

Twenty-two breaks were refused. Among them: pixels counted twice, a window that starts at the first column, a division that rounds toward zero, a limit one too high in each of the pools, the stride or the bounds of the rows used for the columns, and the whole input summed in place of the window.

### Breaks

Seven breaks of the forms without padding were refused: strides swapped, a maximum that starts at 0, a window one column too far, a mean divided by the wrong size, the two limits swapped, one channel read for all, and a sum that starts at 1.

## The matrix product

`QBatchMatMul` multiplies two batches of int8 matrices, as an attention layer does. Its contract covers sizes of any kind, either operand stored transposed or not, and an operand that holds one matrix for all batches:

```rust
ensures {
    specs.Every
        (λ b matrix. specs.Every
            (λ i row. specs.Every
                (λ j made. made ≡ specs.requantized … (specs.sum_over (cond ADJ_X LO LI) (λ k.
                    (specs.entry ADJ_X (specs.batch lhs.now b) i k -ℤ self.now.lhs_zero_point)
                        *ℤ (specs.entry ADJ_Y (specs.batch rhs.now b) k j -ℤ self.now.rhs_zero_point))))
                0 row)
            0 matrix)
        0 output.new
}
```

Here `…` is the requantizer's five fields. `entry` is what a matrix has at a row and a column, which change places if it is stored transposed, and `batch` picks a batch's matrix, or the only one. So each output is the sum of the products of its row and its column, without their zero points, and that sum is [rescaled](#the-int8-rescaling).

The sum is the exact one. The code adds in 32 bits and wraps, but a product is at most 65,025 in size, and tinymind-rs allows no more than 33,025 of them: 2,147,450,625, which is 33,022 short of the 32-bit limit. One product more would exceed it, so the limit that tinymind-rs checks is the largest that is safe.

The code reads the matrices flat, at `i * li + k * lk`, with steps that depend on how each is stored. Most of the proof, in `proofs/Products.antt`, is that this is the element at row `i` and column `k`, in all four cases.

The contract speaks of what the function gives if it returns. That sizes which disagree are refused is checked at compile time in tinymind-rs, and at run time in this copy.

Five breaks were refused: the two steps swapped, a zero point that is added, one zero point used for both operands, a single matrix that isn't shared, and a first product left out.

## Decision trees

`walk_tree` follows a quantized decision tree from its root to a leaf. Its contract is a relation, `Walk`, that says what the walk gives after at most `most` splits:

```
Walk nodes inputs feature value Goes zero n result = Stops nodes value n result
Walk nodes inputs feature value Goes (suc most) n result =
    (((index : ℕ) → n ≡ pos index → length nodes ≤ index) × (result ≡ pos 0))
        ⊎ ((node : _) × (index : ℕ) × (n ≡ pos index) × At nodes index node
            × (((feature node <ℤ pos 0) × (result ≡ value node))
                ⊎ ((pos inputs ≤ℤ feature node) × (result ≡ pos 0))
                ⊎ ((next : ℤ) × (pos 0 ≤ℤ feature node) × Goes node next
                    × Walk nodes inputs feature value Goes most next result)))
```

Read `⊎` as "or" and `×` as "and". Either there is no node `n`, and the result is 0. Or there is, and it is a leaf, whose value is the result; or a split on an input that doesn't exist, which gives 0; or a split, and then the result is that of the walk from the child that `Goes` picks. `Follows`, which is put there, says which: the left one if the input is at most the threshold, else the right one.

So the contract covers malformed trees too, which the C++ reads out of bounds for: a child that isn't there, a feature that isn't there, and a cycle, where the walk stops after as many splits as the tree has nodes. `QDecisionTree::predict` is proved to be this walk, from node 0.

The function works for any type of number that converts to an `i32`, and the contract speaks of what the conversion gives. It returns without a panic if the conversions do.

Five breaks were refused: a strict comparison, the children swapped, a leaf's value that is one off, a missing node that gives 1, and a walk that starts at node 1.

`is_valid` checks a tree before it is used. It is proved to return `true` exactly if every node is a leaf, or splits on an input that exists and has two children that exist. For an ensemble it also says that every root and class exists. It doesn't look for cycles, and the walk above ends in spite of them. The check of a [packed tree](#packed-trees) is proved too. Two breaks were refused, a child and a root one place past the last node.

### Ensembles

`QGbdt` adds up many trees, each of which scores one class. `scores` is proved to start from the base scores, or zeros, and to add to them the leaf that each tree reaches, in order:

```
Boosted Reaches (root ∷ roots) (class ∷ classes) scores result =
    (leaf : ℤ) × Reaches root leaf × Boosted Reaches roots classes (scored scores class leaf) result
```

`Reaches` is the walk above. `scored` adds a leaf to the score of a class and holds it within 32 bits. A tree whose class doesn't exist changes nothing.

`predict` is proved to give the class with the greatest of those scores, and the first one on a tie.

Four breaks were refused: a score that is dropped before the leaf is added, base scores that are ignored, a tie that goes to the last class, and a second class that is never tried.

### Packed trees

`QCompactTree` saves memory by keeping leaves in a table of their own. A reference at or above `LEAF_TAG` stands for a leaf, any other for a node, and a child node always comes after its parent. The contract of `predict` is a relation again, `PackedWalk`, where `next` is the lowest node that the walk may go to:

```
PackedWalk (suc most) next ref result =
    PackedEnd next ref result
        ⊎ ((ref < tag) × (next ≤ ref) × ((node : Node) × (feature : ℕ) × At nodes ref node × Feature node feature
            × (((inputs ≤ feature) × (result ≡ pos 0))
                ⊎ ((child : ℕ) × Goes node feature child × PackedWalk most (suc ref) child result))))
```

`PackedEnd` holds for a leaf, whose value is the result, and for a leaf or a node that isn't there, or a node that comes too early, which all give 0. So a malformed tree can't send the walk in circles, and it ends within as many splits as there are nodes.

**It gives what its tree gives.** The tree importer of tinymind writes both kinds of table, and it isn't part of this. So the theorem, `same_packed` in [`Packed.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Packed.antt), is about any two tables that match. `QCompactTree::predict` and `QDecisionTree::predict` then return the same number for every input, if

- the packed tree is valid, as `is_valid` checks,
- each of its nodes stands for a split of the other tree with the same feature and threshold, whose left and right child its own two stand for (`PackedFrom`). A leaf stands for any leaf with that value, since a packed tree keeps each value once,
- its root stands for node 0, and
- it has no more nodes than the other tree.

The example in `QCompactTree`'s documentation is proved to match its tree in this way. The theorem was also tried on the two functions themselves: a function that compares their results is proved to return `true`. Three false versions were refused: children that are swapped, a leaf that may be a split, and one node too many.

Four breaks were refused: a tie that goes right, the children swapped, a leaf that is one place off, and a node before its parent that is let through.

`is_valid` checks a packed tree before it is used. For all four pairs of feature and reference type, it is proved to return `true` exactly if the root is node 0 or a leaf that exists, and every node splits on an input that exists and has two children that do, each a leaf or a later node.

For it, nine more breaks were refused, and so was a false contract. Among the breaks are a leaf or a feature that is one place too far, a node that is its own child, a right child or a last node that isn't checked, and the leaf tag of the other reference type.

## Bilinear resizing

`QResizeBilinear2D` follows TFLite's integer kernel. Each output pixel has a place in the input, in 1024ths of a pixel, and its value is a mix of the four pixels around that place. The contract, for images of any size up to the 65,536 that the layer accepts:

```rust
made ≡ specs.to_nearest_here 20 (specs.between input.now H W channel
    (specs.resize_at HALF_PIXEL_CENTERS (specs.resize_scale ALIGN_CORNERS H OH) y)
    (specs.resize_at HALF_PIXEL_CENTERS (specs.resize_scale ALIGN_CORNERS W OW) x))
```

`resize_scale` is how far one output pixel goes in the input, `resize_at` where that puts pixel `y` or `x`, and `between` the mix, in 2²⁰ths, all without any limit on the size of a number. `to_nearest_here 20` divides by 2²⁰ and rounds to nearest, ties away from zero, or up in a crate built for [one rounding](#one-rounding-instead-of-two).

The code computes with `wrapping_mul` and `wrapping_add` on `i32`, and casts the result with `as i8`. So the proof shows that none of these ever wraps, and that the cast never cuts anything off: a mix lies between the pixels that it is made of. That isn't obvious at the edges, where a weight can be negative, or larger than 1024. It holds because both pixels are then the same one.

What the contract says is this formula. That TFLite computes the same isn't proved, but the integration test `layout_sweep` compares the layer with tinymind (C++), and the example in tinymind-rs's documentation is checked against the formula.

The layer always returns and [never panics](#which-functions-never-panic) for the sizes and options that it accepts. For this proof, its loops over the output's rows and columns count to their number, where tinymind-rs counts without an end.

Twelve breaks were refused: a lower pixel past the last one, another offset for half pixels, an upper pixel rounded down, a scale that is rounded down or not aligned to the corners, a weight that is one too large, two weights or two pixels taken for each other, the width used for the height in two places, half the rounding, and a division by 2¹⁹.

## Int16 addition

`int16x8::QAdd` adds two tensors of 16-bit values with different scales. Its definition is TFLite's: take each input's zero point off, shift the difference up, rescale it with two roundings, add the two, held within 32 bits, and rescale the sum.

The code has four loops for this. One follows the definition. The other three use `FastAddInput`, which rounds once: one for when the second input needs only a shift, one for the first input, and one for when neither does. All four are proved to write what the definition says, for every element, tensors of any size and every setting:

```rust
made ≡ specs.combined (λ x y. saturated 32 (x +ℤ y))
    (specs.add_input input_a_zero_point left_shift input_a_multiplier input_a_shift)
    (specs.add_input input_b_zero_point left_shift input_b_multiplier input_b_shift)
    multiplier shift zero_point qmin qmax x y
```

`forward`, `forward_in_place` and `forward_in_place_b` have contracts in the same terms, over all elements in memory order, for tensors with one, two or three dimensions. They ask that the lengths agree. In each of the three layouts that `tinymind-rs` implements they do, since they are part of the type.

The code is as in tinymind-rs, except that a closure now states its result type, which a contract on it needs.

Seven breaks were refused: the first input used twice, or the second, a shift one place off, one input's shift or zero point used for the other, a common scale that is wrong for a setting of 0, and the two inputs swapped in place.

## An interpolated table for int16

`int16x8::apply_lut` computes a function such as sigmoid from a table of 513 entries, 128 input steps apart. Two things are proved, for every table and every input:

- The result is the lower entry plus as much of the way to the upper entry as the input is past the lower one, to nearest with ties up. Where 16 bits don't hold a value it wraps, as in TFLite.
- If the upper entry isn't below the lower one, and at most 32767 above it, the result lies between the two.

The function never panics. Whether a table holds the right values for its function is not proved.

Four breaks were refused: six bits of the input in place of seven, the entry after the next, a tie that goes down, and a start from the upper entry.

## Sigmoid and tanh for int16

`sigmoid_int16` and `tanh_int16` follow TensorFlow Lite Micro. They rescale the input, take two neighbours from a table of 256 entries, and go from one to the other in a straight line. Both use the same table, tanh with half the steps, since tanh(x) = 2 sigmoid(2x) - 1.

| Function | What it is proved to do |
|---|---|
| `sigmoid_int16_input` | Give the input times `multiplier / 2^shift`, to nearest with ties up, held to 32 bits |
| `sigmoid_int16` | Give the point on the line between the two entries, to nearest, and past the table 32767. Below 0, give 32768 less what the opposite input gives |
| `tanh_int16` | Give the same line for tanh, and below 0 the exact opposite |

This is for every input, every multiplier and every shift, where a shift below 0 counts as 0 and one above 31 as 31. Neither function ever panics:

```rust
pub fn sigmoid_int16(x: i16, multiplier: i32, shift: i32) -> i16
    panics_only_if { ⊥ }
    ensures { result ≡ specs.sigmoid_16 types.int16x8-sigmoid_table-SIGMOID_INT16 (specs.curve_input x multiplier (specs.curve_shift shift)) }
```

`curve_input` is the exact number, of any size. The code holds it to 32 bits, but the curves have reached their last value long before, so that never shows. For a multiplier from 0 to 32767, the code takes a shorter way in 32 bits. The proof shows that nothing wraps there.

Up to tinymind-rs 0.6.1, larger multipliers counted as 32767, which gave [wrong results](#the-move-to-tinymind-rs-062).

Three things about the results are theorems of their own, in `proofs/Curves.antt`:

- **A larger input never gives a smaller output**, for either function, any shift and any multiplier that isn't negative. The last entries are the tight spot, where the straight line stops and the fixed limit takes over. If the entry before the last were 65535 too, the sigmoid would reach 32768 there, which an `i16` wraps to -32768. It is 65534, which is just low enough.
- **The curves are symmetric.** The sigmoids of an input and of its opposite add up to 1, and tanh is odd. That holds for the rescaled input.
- Five of the six examples in the functions' documentation come out as written.

That the table holds the right values of the sigmoid, and how close the results are to the real functions, is in [the section on the other tables](#the-other-tables-and-what-is-computed-from-them).

Nine breaks were refused: a shift that stops at 29, eight bits of the input in place of nine, a sigmoid limit one too high, a tie that goes the other way below 0, a slope turned around, the sigmoid's steps or its limit for tanh, a tanh that isn't odd, and the wrong constant taken off.

## Softmax for int16

`QSoftmax` in `int16x8.rs` turns a row of scores into shares of 1, where 32768 stands for 1. Its `forward` follows TensorFlow Lite, and `forward_micro` follows TensorFlow Lite Micro, which has a slightly different table. Both are proved to give, for each input:

1. **Its power.** The distance to the row's greatest input is rescaled, and e to that power is read from a table, with a straight line between two entries.
2. **One over the sum of the powers.** This is read from a second table, by the sum's leading bits.
3. **The product of the two**, to nearest with ties up, and kept between 0 and 32767.

The proof is for every row of 1 to 65535 inputs, every multiplier and every shift. A negative multiplier counts as 0, which gives every input the same share. The sum of the powers never wraps. The code's own check of the row's length is what makes that so.

Two more facts are theorems in `proofs/Powers.antt`:

- **A larger input never gets a smaller share**, in the same row and with either table.
- The greatest input always has the power 32762. A comment in the code says 32767, the table's last entry, but the line stops one step before it. What the comment concludes from it, that the sum has at most 17 leading zeros, holds all the same.

How close the shares are to the true softmax is in [the next section](#how-close-the-int16-softmax-is-to-the-true-one).

Eight breaks were refused: the distance taken the wrong way round, the table read one step off, the inputs summed in place of their powers, the sum rounded by the wrong amount, its leading bit left on, a last shift one short, the wrong half in the last rounding, and shares cut at 32766.

One loop was changed for this: the row's greatest value was `input.iter().copied().max()`, and Rattle's library doesn't say what `max` returns. [More on such changes]({{ site.baseurl }}/what-rattle-needed#hand-patches).

### How close the int16 softmax is to the true one

The true softmax of an input is e to its power over the sum of that for the whole row. Two theorems compare it with what `QSoftmax` gives, for every row of 1 to 65,535 inputs, either table, every multiplier that isn't negative and every shift. In units of 1/32,768:

- **Each share is within 10 + 5 n y of the true one**, where `n` is the number of inputs and `y` the true share, from 0 to 1.
- **The shares add up to 1, within 11 + n / 2.**

```
softmax_16_near : … → y * weights multiplier shift (greatest_of row) row ≡ weight multiplier shift (greatest_of row) (get_or row i (pos 0))
    → value (get_or (softmax_16 int16x8-softmax_tables-EXP reciprocal multiplier shift row) i (pos 0)) - whole 32768 * y ≤± whole 10 + whole 5 * (whole (length row) * y)
softmax_16_sum : … → value (sum_of (softmax_16 int16x8-softmax_tables-EXP reciprocal multiplier shift row)) - whole 32768 ≤± whole 11 + whole (length row) * rat (1 // 2)
```

A `weight` is e to the power of an input's rescaled distance from the greatest one, which counts 65,536ths of 10. So the theorems take the rescaling as it is, and don't say that the multiplier and the shift fit a model.

For 10 inputs the first bound is at most 60/32,768, or 0.0018. For 1,000 it is up to 0.15, and beyond about 6,500 it says nothing about a share near 1. That growth is mostly real. The table of `exp` ends at −10, where its entry is 2/32,768, and everything lower counts as that. If 999 of 1,000 inputs are far below the greatest one, that one gets 30,884/32,768 where nearly 32,768 is right, and with 20,000 inputs it gets 14,755. TensorFlow Lite has the same table, so this is how it works there too, and not a mistake of the port. The largest errors found are 19/32,768 for 10 inputs, 58 for 30 and 196 for 100, each with one input far above all the others. They come from trying random rows, and aren't proved.

Three false theorems were refused: a bound of 5 for each share and one of 11 for the sum, whatever the number of inputs, and a power within 1 of its true value. The proofs are in [`Shares.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Shares.antt), [`WholeShares.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/WholeShares.antt) and [`CloseSoftmax.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseSoftmax.antt).

## Softmax for int8

`QSoftmax` in `int8.rs` turns a row of int8 scores into shares of 1, where -128 stands for 0 and each step up is 1/256. It uses no table. Like TensorFlow Lite, it calculates e to a power and a reciprocal in 32-bit integers. The definition it is proved to follow, `softmax_8`, has these steps:

1. **The distance.** Each input less the row's greatest one, so at most 0. A distance below `diff_min` doesn't count, and its output is -128.
2. **Its power.** The distance is rescaled, and split into whole quarters and a rest. For the rest, `exp_near` adds up the first terms of the series of e^x. Each bit of the number of quarters then stands for one factor: e^(-1/4), e^(-1/2), e^(-1) and so on to e^(-16).
3. **The sum of the powers**, each rounded to 19 bits after the point.
4. **One over the sum.** `one_over` starts from a straight line and takes three steps of Newton's method.
5. **The product of the two**, in 256ths, less 128, and kept between -128 and 127.

Every rounding and every limit of the code is in the definition, so the outputs are the same to the last bit:

```rust
pub fn forward<const N: usize>(&self, input: &[i8; N]) -> [i8; N]
    total_if { (0 < N) × (N < 512) }
    panics_only_if { ¬ ((0 < N) × (N < 512)) }
    ensures { result ≡ specs.softmax_8 (specs.larger (pos 0) self.now.input_multiplier) self.now.input_left_shift self.now.diff_min input.now }
```

The proof covers every row of 1 to 511 inputs, which is what the code accepts, and any settings. A negative multiplier counts as 0, and so does a `diff_min` above 0, which leaves only the inputs that are equal to the greatest one. An `input_left_shift` outside 0 to 30 counts as the nearer end.

The code's comments make some claims that the proof needed, and so confirms:

- **No sum overflows.** Each power adds at most 2^19, so 511 of them stay below 2^28.
- **The greatest input adds exactly 2^19**, whatever the settings are, so the sum is never 0.
- **The series stays in range** whatever the input is. The code has a test that goes through every rest. Here it follows from bounds on each term.
- **The last shift is at least 3**, so taking off 128 can't overflow.

`exp_on_negative_values` and `one_over_one_plus_x`, which do steps 2 and 4, have contracts of their own, and are proved never to panic for any 32-bit input. No calculation was changed. A closure names its result type, and the check of the row's length is [a plain block here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks).

How close the shares are to the true softmax, and that a larger input never gets a smaller one, is in [the next section](#how-close-the-int8-softmax-is-to-the-true-one). That the shares add up to 1 isn't proved, and they often don't, as it explains.

Forty-two breaks were refused, and so were ten false contracts. Among the breaks are a constant that is off by one in its last digit, two factors that change places, a factor for a bit that is 0, two or four steps of Newton's method, a greatest input that starts at 0, a distance equal to `diff_min` that is left out, and outputs that stop at 126. The false contracts include no panic for a row of 512 inputs or none.

### How close the int8 softmax is to the true one

Here the true share of an input is e to the power of its exponent over the sum of that for all inputs of the row. The exponent is the one the code calculates, at most 0 and in steps of 1/2^26. An input that is below `diff_min` counts for nothing in both.

**Each share is within 1/256 of the true one**, for every row of 1 to 511 inputs and any settings:

```
softmax_8_near : (multiplier left_shift diff_min : ℤ) (row : List ℤ) (i : ℕ) (x q : ℤ) → ((j : ℕ) (z : ℤ) → At row j z → negsuc 127 ≤ℤ z) → N.◌≤◌ (length row) 511
    → At row i x → At (softmax_8 multiplier left_shift diff_min row) i q
    → let shift = min 30 (positive_part left_shift) in let least_ = least_difference shift diff_min in let top = top_of (negsuc 127) row in
      (y : ℝ) → y * weights_8 multiplier shift least_ top row ≡ weight_8 multiplier shift least_ top x → value q + whole 128 - whole 256 * y ≤± 𝟙
```

The bound can't be smaller. The largest output, 127, stands for 255/256, so an input with a true share of 1 is off by all of 1/256. Before that limit is applied, a share is within 0.7/256, of which 0.5 is the last rounding. Unlike the bound for int16, this one doesn't grow with the length of the row, because the power has no floor that many inputs could add up at.

Two parts have bounds of their own:

- **The power** is within 1,100/2^31 of e^x, for each of the 2^31 + 1 exponents. The largest error found is 492/2^31, and nearly all of it comes from ending the series after five terms.
- **The reciprocal**, times the sum it belongs to, is within 17/2^31 of 1. The largest error found is about 10/2^31. Three steps of Newton's method are enough because the first guess is within 1/16, and each step squares the error and adds at most 16/2^31.

**A larger input never gets a smaller share**, in the same row and for any multiplier that isn't negative (`softmax_8_rises`). The power is put together from quarters, and between two quarters it could go up where it should go down. Within a quarter, the terms rise faster than their roundings can take away. For the 127 places where one quarter ends and the next begins, the proof computes the powers on both sides. A last factor of 244 in place of 242 breaks that order.

**The shares often don't add up to 1.** Each one is rounded to 256ths by itself. In a row of 511 equal inputs, each has 1/511, which is rounded to 1/256, so together they are nearly 2. With one input far ahead of 400 others, each of the 400 gets 0. This is so in TensorFlow Lite too.

Four false theorems and a wrong constant were refused: a share within 0.9/256, a power within 400/2^31, a reciprocal within 5/2^31, a 128th quarter that still falls, and 244 for the last factor. The proofs are in [`SeriesSteps.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/SeriesSteps.antt), [`FiveTerms.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/FiveTerms.antt), [`CloseExponential.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseExponential.antt), [`Reciprocal.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Reciprocal.antt), [`CloseReciprocal.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseReciprocal.antt), [`EightShares.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/EightShares.antt), [`CloseEights.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseEights.antt) and [`OrderedEights.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/OrderedEights.antt).

## The int8 LSTM and GRU cells

`QLstmCell` and `QGruCell` run one time step of a recurrent layer in 8-bit integers. Both are proved for any number of inputs and units, any weights and any settings, and the LSTM for a cell state of `i8` or of `i16`. This is the inference code for a model that was trained elsewhere. The networks that tinymind-rs trains itself are [another matter](#networks-with-gates-lstm-and-gru).

Every gate of a unit starts the same way, with `gate_of`:

```
gate_of = clipped (negsuc 127) (pos 127)
    ((rescaled … (dot input_zero input weights) +ℤ rescaled … (dot hidden_zero hidden back)) +ℤ bias)
```

These are two [dot products](#the-int8-dot-product), one with the inputs and one with the hidden state, each [rescaled](#the-int8-rescaling). Their sum with the bias is exact, and is limited to −128 to 127 once, at the end. The result picks an entry of a table, for the sigmoid or for tanh. `opening` is a sigmoid entry plus 128, so 0 to 255.

A unit of the LSTM then computes, where `z` is the zero point of the cell state:

```
state after = clipped qmin qmax (saturated 32 (saturated 32
    (rescaled … (f * (state before - z)) + rescaled … (i * g)) + z))
hidden after = requantized … (o * tanh table (clipped -128 127 (rescaled … (state after - z))))
```

And a unit of the GRU, where `z` is the update gate and `zero` the zero point of the hidden state:

```
reset = clipped -128 127 (saturated 32 (rescaled … (r * (hidden before - zero)) + zero)), for every unit
n = tanh table (the third gate's sum, with reset in place of the hidden state)
hidden after = clipped qmin qmax (saturated 32 (saturated 32
    (rescaled … ((256 - z) * n) + rescaled … (z * (hidden before - zero))) + zero))
```

The full definitions are `lstm_state`, `lstm_hidden` and `gru_hidden` in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt). What the contracts say with them:

- **Every unit gets its own result**, from its own row of weights, bias and state, with the settings of the right gate.
- **All gates read the state from before the step**, although the code writes the new state over the old one. The exception is the GRU's third gate, which reads `reset`, as it should.
- **The LSTM's hidden state comes from the new cell state**, not from the old one.
- **If the limits cross**, with `qmin` above `qmax`, the result is `qmax`, as in tinymind (C++).
- **No step overflows and nothing panics**, as long as there are at most 65,793 inputs and as many units, the limit of the dot product.

Both cells also [always return](#which-functions-never-panic) under that condition. The LSTM works for any type of cell state that has a conversion to `i32` and back. The contract allows a panic in such a conversion. Those of `i8` and `i16`, the only two types that the crate allows, are proved never to panic and to keep the number.

The contract about the cell state asks that the array have as many entries after the call as there are units. For a Rust array that is always so. The condition is there because Rattle doesn't tell the proof how a borrow on the right-hand side of a `zip` ends.

Fifty-two breaks were refused, and so were nine false contracts. Among the breaks are two gates swapped, a zero point left out or taken from the other input, the first gate's weights for all, a value from the wrong table, a sum that wraps in place of being held, `tanh` of the old cell state, `1 - z` one too small, and a GRU whose third gate reads the hidden state itself. The false contracts include one that says so of the GRU, and one that takes the LSTM's hidden state from the old cell state. Seven more tries were refused only because a fact that the proof names had gone, or for how they were written, so they don't count here.

Not proved: that the tables hold the values of a sigmoid or tanh, or that the rescaling settings fit a model. Those come from the caller. For whole sequences there is another layer, [the next one](#int8-layers-over-a-sequence).

## Int8 layers over a sequence

`int8/sequence.rs` has two layers that take their input step by step: `QLstmSequence`, TensorFlow Lite's integer LSTM, and `QSvdf`, a set of filters over the last frames that keyword-spotting models use. Both are proved for every size that they accept, with any weights and settings.

**The LSTM.** It differs from [the cell above](#the-int8-lstm-and-gru-cells): the gates and the cell state have 16 bits, and the curves are the [int16 sigmoid and tanh](#sigmoid-and-tanh-for-int16). What goes into a gate's curve is `sequence_sum`:

```
sequence_sum = saturated 16
    (saturated 16 (rescaled … (saturated 32 (bias +ℤ dot input_zero input weights)))
        +ℤ saturated 16 (rescaled … (dot hidden_zero hidden back)))
```

Then each unit computes, where `clip` is an optional limit:

```
state after = clipped_to clip (saturated 16
    (saturated 16 (rescaled … (f * state before)) + saturated 16 (rescaled … (i * g))))
hidden after = clipped -128 127 (saturated 32 (zero + rescaled … (o * tanh (state after))))
```

What the contracts say:

- **One step gives every unit its own result.** All four gates read the hidden state from before the step, and the new hidden state comes from the new cell state.
- **A whole sequence is that step, repeated.** For any number of steps, `forward` starts with the hidden state at its zero point and the cell state at 0. Each step starts from the states that the one before it left, and its hidden state is that step's output. The definition is `sequence_run`.
- **A limit of 0 or below is no limit**, and even a negative one can't cause a panic.
- **Nothing overflows or panics** with up to 65,793 inputs and as many units.

Both promises are for any settings, since the int16 tanh now takes any scale. Up to 0.6.1, what the hidden state is was promised only for a tanh multiplier from 1 to 32,767 and a shift from 0 to 30.

**The filters.** `QSvdf` keeps a history for each filter. On each frame it does two things:

```
history after = the history without its oldest entry, and then
    clipped low high (zero + clipped low high (rescaled … (dot input_zero input weights)))
output = clipped -128 127 (rescaled … (saturated 32 (bias + sum)) + output_zero)
```

`sum` adds the products of the histories of a unit's filters with their weights over time. What the contracts say:

- **Every history moves by one entry**, oldest first, and the newest is that filter's own product with the frame.
- **Every output comes from its own filters**, the next `RANK` of them, and from the histories after the frame.
- **It panics only for wrong sizes**: a dimension of 0, a number of filters other than units times rank, or more than 65,793 inputs. The code checks the first two itself.
- **`reset` fills every history with the zero point** of the state.

The code keeps the sum in 64 bits, and so does the definition. The theorem `svdf_exact`, in [`Sequences.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Sequences.antt), says that with fewer than 2³² products for a unit, and numbers of the sizes that the types allow, this is the exact sum.

The layer works for a state of `i8` or of `i16`. The contracts allow a panic in the conversions of the state's type. Those of `i8` and `i16`, the only two types that the crate allows, are proved never to panic. The zero point of an `i16` state is always 0.

As for the cells, some promises ask that an array have as many entries after the call as before. For a Rust array that is always so.

Fifty-one breaks were refused, and so were twelve false contracts. Among the breaks are two gates swapped, the sigmoid where tanh belongs, a limit applied to one side only, a cell state cut to 8 bits, an output written before its step, states that start anew at each step, a history that moves the wrong way or not at all, and one filter too few or too many. The false contracts include a hidden state that comes from the old cell state, any number of filters, and an exact sum with up to 2³³ products. Nine more tries were refused only because a fact that the proof names had gone, or for how they were written, so they don't count here.

Not proved: that the settings fit a model, or that TensorFlow Lite computes the same. The definitions are ours, read from the code and its comments.

## State-space layers

`int8/ssm.rs` has two diagonal state-space layers. Each channel has one 32-bit state and works by itself. In `QStateSpace1D`, the coefficients are the same at every step. In `QSelectiveStateSpace1D`, the kind that a Mamba-style model uses, a gate decides from the input how much of it enters the state. Both are proved, to the last bit, for any number of channels and steps and any coefficients:

```
state after = saturated 32 (times a (state before) + law (times b x))
output = clipped qmin qmax (saturated 32 (saturated 32 (times c (state after) + times d x) + zero))
```

`x` is the input less its zero point. `times` multiplies by a channel's coefficient and rounds, as in [the int8 rescaling](#the-int8-rescaling). The `d` part is optional. `law` changes nothing in the first layer. In the second it is

```
law drive = (drive * gate + 2^14) / 2^15, rounded down
gate = clipped 0 32767 (saturated 32 (times gate_weight x + gate_bias))
```

What the contracts say:

- **One step gives every channel its own result.** A channel's new state and output depend only on its own input, state and coefficients. The output reads the new state.
- **A whole sequence is that step, repeated.** `forward` starts from a state of 0, whatever the state held before. It leaves the state that the last step left.
- **A stream can be cut anywhere.** Going on from the state that the first part left gives the same outputs as the whole sequence would. Those are the theorems `stream_state` and `stream_outputs`, in [`StateSpace.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/StateSpace.antt).
- **The gated drive always fits 32 bits**, as a comment in the code says.
- **They never panic**, except for 0 channels or 0 steps, which tinymind-rs refuses when it is compiled. That holds for crossed limits too: with `qmin` above `qmax`, every output is `qmax`.

As for the other layers, some promises ask that an array have the same shape after the call as before. For a Rust array that is always so.

Thirty-five breaks were refused, and so were twelve false contracts. Among the breaks are a channel that uses another one's shift, the drive's coefficient for the decay, an output that reads the old state, the two limits swapped, a skip path left out, a gate that may be negative or go up to 32,768, a gated drive that is rounded down, and a sequence that doesn't start from 0. The false contracts include a step that never panics, not even for 0 channels, a sequence that goes on from the old state, and a stream that starts again where it is cut. Three more tries were refused only because a fact that the proof names had gone, so they don't count here.

Not proved: that the coefficients fit a model, or how close the layers come to a state space on real numbers. The definitions are ours, read from the code and its comments.

## Between int8 and the Q formats

A model can run some layers in int8 and others in a Q format such as Q8.8. `int8/bridge.rs` converts between the two, with integers or through floating point. Both halves are proved, the floating-point one [below](#the-same-through-floating-point), for every Q format that the crate has: 16 or 32 bits, rounding either way, wrapping or saturating.

```
raw_from_affine = saturated bits (rescaled multiplier shift (saturated 32 (value - zero_point)))
affine_from_raw = clipped -128 127 (clipped qmin qmax (saturated 32 (rescaled multiplier shift raw + zero_point)))
```

`rescaled` is [the int8 rescaling](#the-int8-rescaling). What the contracts say:

- **From int8 to a Q format**, `affine_to_qvalue_int` gives the raw word `raw_from_affine`. A result that is too large for the format stops at the end of its range.
- **From a Q format to int8**, `qvalue_to_affine_int` gives `affine_from_raw`. Whatever the limits are, the result stops at the ends of int8. If both limits are int8 numbers, as they should be, that changes nothing, and the result is the same `requantized` value that [an int8 layer](#the-int8-dense-layer) gives for a sum.
- **The buffer forms** convert each value at its place, as far as the shorter of the two buffers goes. They write nothing else in what they cover.

Each of the eight formats is proved to give its true range, to read its raw word exactly, and not to panic if its number of fractional bits is allowed.

Twenty-seven breaks were refused, and so were nine false contracts. Among the breaks are a zero point that is added where it should be taken away, a sum that wraps, the two ends of the range swapped, a shift the other way, a buffer that starts one value late, a range that is one too short, and a raw word cut to 8 bits. The false contracts include a source buffer that is always converted whole, limits of any size, and a format with any number of fractional bits.

The conversions never panic for a format that the crate allows. Not proved: that a longer target keeps its other values, since Rattle's contracts don't say what a `zip` leaves behind when it stops. Nothing is said about parameters that fit a scale. The definitions are ours, read from the code and its comments.

## The same through floating point

The other half of `int8/bridge.rs` goes through `f32`, and `qformat.rs` has a way to `f64` and back. Their contracts say which operations give the result, in which order, each rounded as IEEE 754 says. A NaN has bits that no operation looks at, so results are compared up to those.

```
real_from_raw    = raw as f32 * 2^-FRAC
raw_from_real    = saturated bits (rounded_real (x * 2^FRAC))
affine_from_real = clipped -128 127 (clipped qmin qmax (saturated 32 (rounded_real (x * (1 / scale)) + zero_point)))
rounded_real x   = to_signed 31 (to_whole ties_away binary32 x)
```

- **`qvalue_to_float`, `float_to_qvalue`, `affine_dequantize`, `quantize_by_reciprocal`**, which was `affine_quantize` up to 0.9.1, and the two that join a pair of them, `qvalue_to_affine` and `affine_to_qvalue`, give these for every input, infinities and NaN included. So do the six buffer forms, at each place that both buffers have.
- **`to_f64`** is the raw word over `2^FRAC`, and **`from_f64_trunc`** drops the fraction of `x * 2^FRAC` and stops at the ends of the storage. **`from_f64`**, new in 0.9.0, looks at the fraction that was dropped, and moves the word one away from zero if it is at least one half. The contract states these operations. That the result is the nearest value of the format isn't proved.
- **`read_f32`** gives the float whose bits are the four bytes at its place in a weight file, and `None` past the end.
- **`teacher_forcing_ratio`** is what is left of the schedule over all of it, and 0 at its end.

`rounded_real` is the nearest whole number, with ties away from zero, held to the range of an `i32`. That is what the comments in the code say, and a [section below](#rounding-an-f32-to-the-nearest-whole-number) tells how it is proved.

Four theorems in [`Singles.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Singles.antt) and [`Nearest.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Nearest.antt) say what that means in real numbers:

- **`double_exact`, `double_back`**: `to_f64` is exact for every format, and `from_f64_trunc` gives the same raw word back.
- **`single_exact`**: `qvalue_to_float` is exact for a raw word of at most 24 bits, so for every 16-bit format.
- **`single_back`**: `float_to_qvalue` gives the same raw word back if it has at most 24 bits, so again for every 16-bit format.

The last bound can't be higher: the next odd word, 16,777,217, needs 25 bits, which an `f32` doesn't have. The theorem `single_off` states that case.

Twenty-one breaks were refused, among them 1.5 added where it should be one half, a halving too few, a zero point that is left out, limits that are swapped, a buffer that isn't written, and a share of the steps that are done instead of those left. So were two theorems that were false for the code of 0.6.3: that the word 8,388,609 comes back unchanged, and that 0.49999997 rounds to 0. Both are true now.

`from_f64_trunc` never panics if the format is allowed, and neither do the four conversions to a Q format. Not proved: that a longer target keeps its other values, as above.

### Rounding an f32 to the nearest whole number

Adding one half and dropping the fraction looks like rounding to nearest, but the sum is itself rounded to an `f32`, and that can go wrong. Up to 0.6.3 the code did this, and it gave 1 for 0.49999997, the largest `f32` below one half, and moved each odd whole number from 2^23 to 2^24 by one. The proofs [turned that up](https://github.com/danmcleran/tinymind-rattle/blob/main/upstream/README.md). The code now adds that largest `f32` below one half, which is 1/2 - 2^-25, in place of one half:

```rust
const BELOW_HALF: f32 = 0.5 - f32::EPSILON / 4.0;
if x >= 0.0 { (x + BELOW_HALF) as i32 } else { (x - BELOW_HALF) as i32 }
```

It isn't obvious that this is right. For 0.5 the exact sum is 1 - 2^-25, just below 1, and only the rounding of the sum lifts it to 1. The theorem `added_half` in [`Nearest.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Nearest.antt) says that it is right for every `f32`, infinities and NaN included. For *x* of at least 0, let *n* be the whole number nearest to it. The proof shows that the rounded sum lies from *n* up to, but not including, *n* + 1:

- **A whole *x*** is itself an `f32` that is less than one half away from the exact sum, so the rounded sum can't be further away than that.
- **An *x* just above *n***, for *n* of at least 1, can't be carried up to *n* + 1. *x* + 1/2 is an `f32` too in that case, and is still below *n* + 1.
- **An *x* below *n*** is at least *n* - 1/2. If it is exactly that, the sum misses *n* by 2^-25. The `f32` values there are at least 2^-23 apart from 1 on, so the nearest one is *n*. For *n* = 1 it is a tie, which goes to 1.
- **An *x* below one half** gives a sum that is closer to the largest `f32` below 1 than to 1.

Three breaks were refused: plain one half again, the `f32` before the right one, and a negative *x* that isn't moved down.

The same holds for `f64`, with the largest `f64` below one half. That proof is in [`Nearest64.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Nearest64.antt). The int8 training code [rounds its float deltas](#float-deltas) in this way.

## Depthwise convolution for int16

`QDepthwiseConv2D::forward` in `int16x8.rs` has 16-bit inputs, 8-bit weights and 64-bit biases. It is proved for every size, stride and padding that its size check accepts. Each output is its channel's bias plus the products of that channel's inputs in the window, less the zero point, with the filter's weights. They are added exactly, as [in the dense layer](#the-same-with-16-bit-inputs), and the channel's own requantizer rescales the sum.

The code has two ways to add up a window:

- **At most 255 taps.** It goes through the window once for all channels, and keeps their sums in 32 bits. The proof shows that such a sum is exact: 255 products of a 16-bit difference and an 8-bit weight come to at most 2,139,062,400, just below the limit of 2,147,483,647.
- **More taps.** It goes channel by channel, and adds each product to the 64-bit sum.

Both give the same result, as the specification has only one. It is the one of the int8 layer but for the wider sum and [the int16 rescaling](#the-int16-rescaling).

The layer's code is the same as in tinymind-rs, but that its size check is [a plain block here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks).

Six breaks were refused: a zero point that is added, a tap's row and column swapped, the strides taken for each other, every channel reading the first channel's input, the padding at the bottom taken for the one at the top, and the first channel's bias for all.

## Convolution for int16

`QConv2D::forward` and `QConv2DPerChannel::forward` in `int16x8.rs` are proved for every size, stride and padding that their size check accepts, and any number of channels and filters. Each output is its filter's bias plus the products of the window's inputs, less the zero point, with the filter's weights, as [for int8](#convolution). They are added exactly, as [in the dense layer](#the-same-with-16-bit-inputs), and [the int16 rescaling](#the-int16-rescaling) follows.

The code has several ways to get there:

- **At most 255 products in a window.** It copies the window into an array, with the zero point in the padding, and takes one 32-bit dot product per filter. The proof shows that the array holds the padded window, and that the 32-bit sum is exact.
- **The same with a zero point of 0, and two filters or more.** It copies two neighboring windows, and runs two filters over both at a time. The proof shows that each of the four sums gets to the right output with the right bias and requantizer, that an odd last filter gets both of its outputs, and that an odd last pixel is done too.
- **More products.** It goes tap by tap, skips the padding, and adds each tap's dot product to the 64-bit sum.

All of them give what the one specification says.

tinymind-rs turns the two-by-two path off for processors without 32-bit atomic instructions, such as ARMv6-M. [The copy here]({{ site.baseurl }}/what-rattle-needed#hand-patches) has it on, as it is on x86-64. With it off, the other paths do all the pixels.

No loop or calculation of the layer was changed. Besides the contracts, the patch states the result type of a closure and gives the macro that writes the two layers one more argument, which names the part of the contract that differs. The size check is [a plain block here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks), as in the other layers, and has one more line, which asks that the weights of a filter fit a machine word.

Twelve breaks were refused: strides swapped in the copied window and in the layer, a second pixel copied from the first's place, two of the four sums swapped, a second filter with the first's bias or the first's requantizer, an odd filter that gives the second pixel the first's sum, single pixels that start one late or leave out the zero point, paddings swapped in the tap-by-tap path, one window used twice in the two-by-two dot product, and the first filter's requantizer for all filters. Five more were refused only because a fact that the proof names had gone, so they don't count here.

## Int16 layers with 32-bit biases

The module `int16x8::acc32` has a second set of the int16 layers, for models whose biases are 32-bit numbers: `QDense`, `QDensePerChannel`, `QConv2D`, `QConv2DPerChannel` and `QDepthwiseConv2D`. They end with a 32-bit sum and rescale it with `Requantizer32`. All five are proved for any size, and the convolutions for every stride and padding that their size check accepts.

The definition of the sum is one line:

```
held_sum bias sum = saturated 32 (bias +ℤ wrapped 64 sum)
```

`sum` is the exact sum of the products: [a dot product](#the-int8-dot-product), or a window's as [for int8](#convolution). A total that doesn't fit in 32 bits is held at the nearest end of the range. tinymind-rs says that only the exact total is held, so a partial sum may leave the range and come back. The definition says that too, because it limits the sum once, at the end.

The code has two ways to add up:

- **At most 255 products.** They are added in 32 bits, and then the bias, which is held. The proof shows that the products alone always fit.
- **More.** They are added in 64 bits, and `held` adds the bias and limits the total.

Both give what the one definition says. The `wrapped 64` in it is there for sums that no real layer has: up to 2⁴⁰ products, which is about a million times a million, it is proved to change nothing.

Since 0.9.0 both sets are the same code, with the requantizer as a parameter that also decides the type of the biases, and one proof covers both. No loop or calculation was changed. The size check is [a plain block here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks).

Forty-four breaks were refused, and so were nine false contracts. Among the breaks are a bias that wraps in place of being held, 510 products added in 32 bits, a window's channels left out of the test that picks the accumulator, paddings or strides swapped, a sum that starts at 1, the 32-bit sum used where the 64-bit one belongs, and the first filter's bias or requantizer for all. The false contracts include one that says no sum ever wraps, and one that says 2⁴¹ products are always added exactly. Six more breaks were refused only because a fact that the proof names had gone, so they don't count here.

## General and transposed convolution

`QConv2DGeneral` and `QConvTranspose2D`, in `int8/conv_general.rs`, are the convolutions that the fast layers leave out. Both are proved for any size, kernel, stride and padding that they accept, and any number of channels and filters.

**The general one** has dilation, where the taps of a kernel lie some rows and columns apart, and groups, where a filter sees only its own group's channels. The specification follows that:

```
channels_of first count rows = map (map (λ pixel. take count (drop first pixel))) rows

general_total zero_point channels filters groups rows top left down across biases f row column filter =
    saturated 32 (bias_at biases f
        +ℤ spread_sum zero_point channels (channels_of (f / (filters / groups) * channels) channels rows)
               top left down across row column filter)
```

`spread_sum` is the sum of [the plain convolution](#convolution), but for its steps from tap to tap, `down` and `across`. With one group and no dilation the two are proved to be the same, so there the layer gives what `QConv2DPerChannel` gives. The code skips a tap whose channels it can't read, without a word. The proof shows that this happens in the padding only, because the size check makes every group lie within the pixel.

**The transposed one** makes an image larger. An input pixel spreads over the outputs that the kernel covers, so TensorFlow Lite Micro goes through the inputs and adds each one's products to a buffer as large as the output. tinymind-rs goes through the outputs, and looks for the pixels that reach each one. Its documentation says that the sums are the same, and the contract makes it a theorem. It sums over every tap and every pixel, and counts the products of those that meet at the output:

```
meets stride pad out index tap = eqb (index * stride + tap) (out + pad)
```

A tap meets at most one pixel in each direction, and only one tap in `stride` meets any. The size check relies on that: it limits the taps that can meet a pixel, not all taps, to what always fits in 32 bits. The proof counts them, so a sum never wraps, and a large bias stops at the end of the range.

No code of these layers was changed but for [their size checks]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks).

Thirty-four breaks were refused, and so were eight false contracts. Among the breaks are the dilation of the rows used for the columns, a group that starts one channel late, a bias of the next filter, a tap that loses the sum so far, a pixel found although the stride doesn't divide its place, a row looked up with the stride of the columns, and a size check that forgets the channels. The false contracts include the convolution without its dilation, with a single group, and with the wrong filter's bias.

## Weights from a palette

A palettized layer stores each weight as an index of 1 to 7 bits into a table of values. The indices are packed into one stream, highest bit first, without gaps, so an index can cross from one byte to the next. `palette_index` says what index `k` is, one at a time. The layers need them faster, and get them in two other ways.

| Function | What it is proved to do |
|---|---|
| `decode_run` | Write any run of weights to a slice, starting anywhere in the stream. It takes the weights up to a multiple of 8 one at a time, then groups of eight, whose indices fill whole bytes and fit one 64-bit word, and then the rest. Every weight is the right one |
| `BitReader` | Give the indices one after the other, from any place on. It holds at most 7 bits of the last byte |
| `Palette::table`, `Palette::reader`, `Palette::decode` | Start at the right table and the right bit |
| `QDensePalettized::forward` | Give each output from the exact sum over that row's weights plus its bias, limited to 32 bits and rescaled |

The dense layer has two passes. For up to 1024 inputs it decodes a row and sums that. For more, it reads the indices as it sums. Both have the same contract:

```rust
(rq : _) → specs.At self.now.requantizers.now output rq
    → made ≡ specs.requantized rq.multiplier rq.shift rq.zero_point rq.qmin rq.qmax
        (specs.total self.now.input_zero_point input.now self.now.biases output
            (specs.palette_row values table indices BITS (output * IN) IN))
```

`palette_row` is the row's weights, each looked up on its own. This is the contract of `QDensePerChannel` with such a row in place of a stored one. So the layer gives what the plain layer gives for the decoded weights, which its documentation says.

The contract assumes that one number fits a machine word: the number of the last index's bits, with room for eight more indices. A place past the end of the values counts as 0, however large it is, since the code holds it at the largest `usize` and doesn't let it wrap. That the size check on `PACKED` guarantees enough bytes is not part of the contract: indices past the end of the data read as 0.

The convolutions with a palette [are proved too](#convolutions-with-packed-weights).

Thirteen breaks were refused: tables at the wrong distance, a reader that starts a byte late or keeps a bit from before its place, bits that stay after they are read, a byte pushed up by 7 places and not 8, a table index cut to six bits, a first part that is one weight too long, groups that start at the wrong byte, are read in reverse or move on by one byte too few, a last part that starts one weight late, and a wrong first weight for a row in each of the two passes.

## Convolutions with packed weights

A filter's weights can be packed as well: `QConv2DInt4` and `QDepthwiseConv2DInt4` keep two per byte, and `QConv2DPalettized` and `QDepthwiseConv2DPalettized` keep indices into a table, with one table for all filters or one each. All four are proved for every size, stride and padding that their size check accepts. Each output is its filter's bias plus the products of the window's inputs, less the zero point, with the filter's unpacked weights, limited to 32 bits and rescaled, as [for plain int8 weights](#convolution).

Each layer has two ways to get there, and picks one by its number of weights:

- **Up to 1024 weights.** It unpacks all of them into an array first, and then runs the plain convolution.
- **More.** It reads each weight from the stream as it sums. Taps in the padding add nothing, and their weights still have to be counted, or every later tap would get the wrong ones.

Both have the same contract, so which one runs can't change a result. The weights appear in it as a function from a place in the stream to a weight:

```
streamed_filter weight first height width channels
```

This is the filter whose first weight is at `first`. For the 4-bit layers `weight` is `nibble_at packed`, and for the palettized ones it is `palette_weight` with the filter's table.

The palettized contracts assume that one number fits a machine word: the number of bits in all the indices, with room for eight more indices. The 4-bit contracts need no such assumption. As in the other packed layers, the contracts don't say that the size check on `PACKED` guarantees enough bytes. All four layers are proved to return, and [never to panic](#which-functions-never-panic).

No loop or calculation of these layers was changed, but the palettized ones call `decode_run`, where [one loop is written differently here]({{ site.baseurl }}/what-rattle-needed#hand-patches). The patches add the contracts, and the size checks are [plain blocks here]({{ site.baseurl }}/what-rattle-needed#const----blocks-become-plain-blocks).

Thirty-two breaks were refused. For the 4-bit layers, 15: among them a counter that doesn't move on, moves by two or isn't counted in the padding, a tap that starts one weight late, a filter that starts at the wrong weight, swapped strides or paddings, a weight's row and column swapped, and a zero point that is added. For the palettized ones, 17: among them the first filter's table for all, the wrong first weight, one weight for all channels of a tap, the first channel's input for all, an index one too high, and a missing value that counts as 1 in place of 0. For nine of these the size conditions stop holding too, so they were tried again with those left open, and each was still refused at the changed place.

## The FFT's order, a Q table and a table index

**Bit reversal.** A radix-2 FFT first moves each sample to the place whose number has the same bits in reverse. tinymind-rs doesn't keep a table of those places. It steps a second counter `j` through them, by adding 1 at the top bit and carrying down, and exchanges `i` with `j` when `i < j`. `bit_reverse_permute` is proved to do what the definition says, for any power of two:

```
reversed zero n = 0
reversed (suc bits) n = n % 2 * 2 ^ bits + reversed bits (n / 2)
```

Entry `k` of the result is entry `reversed bits k` of the input, in the real and the imaginary part. The proof shows that the carry gives the next reversed number, that reversing twice gives the number back, and so that each pair is exchanged once. The rest of the FFT is in [the next section](#the-fft).

**The Q table.** `QTable::q_value` gives what the table has for a state and an action, if it has them, and `set_q_value` changes that value and nothing else. If the state or the action is out of range, reading a table of Q values gives 0, and writing leaves any table as it was. For a table of floats the contract doesn't say what is read there. The contracts are written on the trait `QValues`, which `QTable` implements. The other implementation, `QNetwork`, [promises less](#q-values-from-a-network).

**The softmax table's index.** `softmax_lut_index` gives the difference from the largest value plus 255, cut off at 0, and always an index of the table's 256 entries.

**Products of two columns.** The int8 linear attention layers multiply two matrices column by column. `centered_sum` gives one entry: the sum of the products of two columns, each value less its zero point. It adds up to 33,025 rows in 32 bits, and more in 64 bits, clamped to 32 at the end. The contract says the same for both: for int8 values and zero points, the result is the exact sum, clamped to 32 bits. So the limit in the code is right, and nothing wraps, for up to 2⁴⁷ rows. The softmax attention layers use it too. The contract holds for whatever the two iterators yield, and says that the function returns if both of them run out. That the layers pass the right columns is proved in [the section on attention](#attention). Six breaks were refused, among them a clamp one off at either end, a zero point left out, and a sum that forgets what came before.

Seventeen breaks were refused, with those of `pack_palette_indices` among them: indices packed lowest bit first, one bit late, one place too low in the byte or with a bit cut off, a sample exchanged with itself, every pair exchanged twice, an imaginary part that stays, a real part that is copied one way, a carry that starts one bit low or skips bits, a difference taken the other way round, a clamp at -254, an index one too low, state and action swapped in a read and in a write, a write that keeps the old value, and a future value that is always the first action's.

What Q-learning picks from these values is in [a later section](#the-best-action).

## The FFT

`QFft1D` in `int8/fft.rs` transforms N complex numbers of 16 bits in place. Its `forward` is proved to give, in every bin and to the last bit, what the textbook's recursive definition gives: the FFT of the even samples and that of the odd ones, joined by one butterfly.

```
fft scale cos sin zero sample index = sample 0
fft scale cos sin (suc bits) sample index =
    let place = index % 2 ^ bits in
    let even = fft scale cos sin bits (λ n. sample (2 * n)) place in
    let odd = fft scale cos sin bits (λ n. sample (2 * n + 1)) place in
    let t = turned (complex_at cos sin (place * (length cos / 2 ^ bits))) odd in
    cond (ltb index (2 ^ bits)) (butterfly_top scale even t) (butterfly_bottom scale even t)
```

`turned` multiplies by the twiddle factor, with each product rounded down. A butterfly adds or subtracts, halves the sum, rounded down, if `scale` is true, and saturates it to 16 bits. The definition says nothing of blocks, strides or bit reversal, which are how the code gets there without more memory:

```rust
pub fn forward(&self, real: &mut [i16; N], imag: &mut [i16; N])
    ensures {
        (bits : ℕ) → N ≡ 2 ^ bits → bits ≤ 31 → (k : ℕ) → k < N
            → specs.complex_at real.new imag.new k
                ≡ specs.fft true self.now.twiddle_cos.now self.now.twiddle_sin.now bits (specs.complex_at real.old imag.old) k
    }
```

- **The order.** Each stage runs twiddle by twiddle, where the C++ code runs block by block. The proof goes through the code's order and shows that no butterfly reads what another one of its stage has written.
- **A shortcut that changes nothing.** On processors without 32-bit atomics, such as the Cortex-M0+, a butterfly skips the four saturations if both products fit in 16 bits. The contract holds with and without it, so it never changes a result.
- **`inverse`** is proved to give the conjugate of the unscaled transform of the conjugate, where the negative of -32,768 is 32,767. Up to tinymind-rs 0.4.12 it was -32,768 itself.
- **`magnitude_squared`** is proved to give the sum of the two squares, up to 2³¹ - 1.
- **It always ends, and never panics.** Both are proved of `forward`, `inverse` and `magnitude_squared`, for any samples and tables, on 32-bit and 64-bit machines, if N is a power of two from 2 to 2³¹ and `HALF` is half of it. Those are the sizes for which the transforms compile. No sum of a butterfly leaves 32 bits, no index leaves its array, and no counter leaves a `usize`.

Two loops in there could run forever if they were wrong: the one that steps through a stage's blocks, and the one that carries when it counts in reversed bits. The proof gives each of them a number that falls with every turn. A version of the second loop that waits for a 1 where it should wait for a 0 is refused: it would shift its bit out and then turn forever.

The proof holds for every power of two up to 2³¹ and for any twiddle tables. The limit is the code's own: its list of stages ends there, and a longer transform doesn't compile under rustc. The proof is in [`Fourier.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Fourier.antt).

The definition was also written out in Python. It gave the numbers in tinymind-rs's documented example, and for random samples, with N from 2 to 128, it stayed within 5 of the exact transform divided by N. That is a test, not a proof.

Thirty breaks were refused, and so were five false contracts. Among the breaks are a product with the wrong sign, a sum that isn't halved, a shortcut that checks only one of the two products, a stage that is left out or runs twice, a stride left out, the two tables swapped, and a conjugate left out.

Not proved: how close the result is to the exact transform, or that nothing saturates. The proof holds for any twiddle tables, and those that `build_fft_twiddles` makes [hold cosines and sines](#tables-of-cosines). The transform for real samples is in [the next section](#the-fft-of-real-samples).

## The FFT of real samples

`QRFft1D` in `int8/fft.rs` transforms N real samples and gives bins 0 to N/2; the other bins of a real signal are their mirror images. It packs the samples in pairs into N/2 complex numbers, transforms those, and splits the result. Its `forward` is proved to give, in every bin and to the last bit, what this definition gives:

```
real_fft cos sin bits input index =
    let z = packed_fft cos sin bits (packed input) in
    let edge = λ (sum : ℤ). saturated 16 (floor_div sum (cond (eqb bits 0) 2 1)) in
    cond (eqb index 0) (edge ((z 0).0 +ℤ (z 0).1) , pos 0)
        (cond (eqb index (2 ^ bits)) (edge ((z 0).0 -ℤ (z 0).1) , pos 0)
            (split (complex_at cos sin index) (z index) (z (2 ^ bits - index))))
```

`packed` makes the even samples the real parts and the odd ones the imaginary parts. `packed_fft` is the scaled FFT of [the last section](#the-fft), except that its first stage takes a quarter of each sum instead of a half, rounded down, which leaves room for the split. `split` takes bin `index` and its mirror apart into the even samples' part and the odd ones', turns the odd part by the twiddle factor and adds the two, with each rounding and saturation. Bins 0 and N/2 are real, and come from bin 0 alone.

```rust
pub fn forward<const BINS: usize>(&self, input: &[i16; N], real: &mut [i16; BINS], imag: &mut [i16; BINS])
    ensures {
        (bits : ℕ) → N ≡ 2 ^ (bits + 1) → bits ≤ 31 → (k : ℕ) → k < BINS
            → specs.complex_at real.new imag.new k
                ≡ specs.real_fft self.now.twiddle_cos.now self.now.twiddle_sin.now bits input.now k
    }
```

- **Three loops in one.** The code loads the samples in bit-reversed order and runs the first stage in the same loop, stepping the reversed counter by hand. The proof uses the carry lemmas of [bit reversal](#the-ffts-order-a-q-table-and-a-table-index) again.
- **The same stages.** The other stages are `QFft1D`'s, called from the second one on. Their contract is now about any transform that is built up by those butterflies, so both FFTs use it.
- **The split works in place**, from both ends to the middle. The proof shows that each turn reads the two bins before it writes them, that no later turn reads them, and that the middle bin, which is its own mirror, is written once.
- **Two samples** are a case of their own: no stage runs, and the halving is done at the end.
- **It never panics** for a length, a half and a number of bins that fit each other, on 32-bit and 64-bit machines. No sum of a butterfly or of the split leaves 32 bits, no index leaves its array, and no counter leaves a `usize`. It always ends, too, by the argument [above](#the-fft).

The proof holds for any twiddle tables, for every power of two from 2 to 2³², and with and without the Cortex-M0+ shortcut. In the checked copy, the packed numbers go through two local arrays on their way into the stages and back, because Rattle's contract for `split_first_chunk_mut` doesn't say that writes to the part reach the whole ([what Rattle needed]({{ site.baseurl }}/what-rattle-needed)).

The definition was also written out in Python, next to a port of the code. The two agreed on 96 inputs, with N from 2 to 256 and many samples at the limits of 16 bits, and stayed within 9 of the exact transform divided by N. That is a test, not a proof.

Thirty-five breaks were refused, and so were eight false contracts. Among the breaks are a pair loaded from the wrong place, a quarter that is a half, a stage too many or too few, a middle bin left out, a mirror that gets the other's twiddle factor, and an edge that wraps.

Not proved: as for `QFft1D`, how close the result is to the exact transform, or that nothing saturates.

## The log-mel spectrogram

`int8/mel.rs` turns a frame of 16-bit samples into the features that a speech or vibration model reads. `QLogMelSpectrogram` gives the natural log of the energy in each mel band, and `QMfcc` turns those into MFCCs. Both are proved, for every frame length that the code accepts, to give exactly what this definition gives:

```
log_mel mel frac bits frame before =
    let z = windowed_all mel.preemphasis before frame mel.window.now in
    let shift = block_shift (greatest_size z) in
    let bins = real_fft mel.twiddle_cos.now mel.twiddle_sin.now bits (map (shifted_by shift) z) in
    let offset : ℤ = pos (2 * (bits + 1)) -ℤ pos 106 +ℤ pos 2 *ℤ shift in
    cond (eqb (greatest_size z) 0) (map (λ _. mel.log_floor) mel.band_start.now)
        (band_levels (energy_level frac offset mel.log_floor) bins (2 ^ bits + 1) mel.weights.now mel.band_start.now mel.band_length.now)
```

Step by step, that says:

- **The window.** Each sample, less the coefficient times the one before it, is multiplied by its window value. Nothing is rounded there, and nothing overflows.
- **The scale.** The whole frame is shifted so that its largest value has 15 bits. The proof shows that every shifted sample then fits 16 bits, so the cut to `i16` loses nothing.
- **The bins** are those of [the FFT of real samples](#the-fft-of-real-samples), which is proved above.
- **The energy of a band** is the exact sum of each bin's squared size times its weight. The code adds with `wrapping_add`, and the proof shows that no band comes near 64 bits. A band that reaches past the last bin or the last weight counts only what is there.
- **The log.** An energy's log is taken in base 2 from a table, the frame's scale is added back, and the sum is turned into a natural log and kept from `log_floor` to 32,767. A silent frame, or a band without energy, gives `log_floor`.

`forward` is also proved to end, and never to panic, for any samples, tables and band edges, if the sizes are ones that compile under rustc:

```rust
total_if { specs.IsFrameSize 65535 N HALF BINS BANDS LOG_FRAC_BITS }
panics_only_if { ¬ specs.IsFrameSize 65535 N HALF BINS BANDS LOG_FRAC_BITS }
```

That is a power of two of at least 4 samples, half of it, one bin more than that and at most 65,535, at least one band, and at most 14 fractional bits. The code checks the same sizes itself.

The two functions for the log have contracts of their own. `log2_q30` never panics, and `natural_log_from_log2_q30` doesn't for up to 14 fractional bits and a log up to 2⁴⁰ in size. The log of a band stays far below that: with the scale added back it is at most 2³⁹ in size.

An MFCC is the rounded sum of the products of a row and the log energies. With at most 65,535 bands neither the sum nor the result wraps, and since 0.6.2 more don't compile. So the contract promises the exact number for every size that does, and that `forward` ends without a panic for each of them: at most 65,535 bands, and at least one coefficient but no more than there are bands. At 65,536 bands it would be false.

Forty-one breaks were refused, and so were eleven false contracts. Among the breaks are a table index that is a bit short, a table out of order, a constant for ln 2 that is one too low, a sample swapped with the one before it, a frame scaled by one bit too much, sine and cosine swapped, a scale that is off by one when it is added back, a band that loses its last bin or starts at the wrong weight, and an MFCC rounded by a quarter. The false contracts include an MFCC that is exact for 65,536 bands, a window step that never overflows for any coefficient, and weights that start over for every band.

The table's base-2 logarithm is [within 0.00018 of the true one](#the-other-tables-and-what-is-computed-from-them). Not proved: how close the features, after the change to natural logarithms and the last rounding, are to exact ones. The definition is ours, read from the code and its comments, and not a proof that the features equal torchaudio's. The contracts also ask that the output array keeps its length, which its type makes true for every caller but which Rattle doesn't tell the proof. `QBandEnergies`, which uses the same log, is in [the next section](#band-energies).

## Band energies

`QBandEnergies` in `int8/features.rs` is for vibration and other sensor signals. It takes a frame through a window and the FFT, like the spectrogram above, and gives the log energy of each of a set of frequency bands. It also sums up the whole spectrum in three numbers: its log energy, its strongest bin and its mean bin. All of it is proved to give exactly what a short definition gives, for each frame length that the code accepts, 4 to 16,384. This is the part about the spectrum:

```
spectrum_summary bands frac bits frame =
    let first = bands.first_bin in
    let powers = powers_from (scaled_bins bands bits frame) (2 ^ bits + 1) first (suc bands.last_bin - first) in
    cond (eqb (greatest_size (paired ◌*ℤ◌ frame bands.window.now)) 0)
        (record { broadband = bands.log_floor; peak_bin = first; centroid = 0 })
        (record { broadband = band_level bands frac bits frame (power_sum powers); peak_bin = first + strongest powers; centroid = centroid_of first powers })
```

- **A band** is a run of bins, and its energy is the sum of their powers. Bins past the last one count for nothing.
- **The strongest bin** is the lowest one if several are equally strong.
- **The mean bin** weights each bin by its power. The code gives it in 1/256 of a bin, by a division with 9 fractional bits, plus 1, halved. The proof shows that this is the exact quotient to nearest, with ties up, and 0 for a spectrum without power.
- **A sum without products.** The code doesn't multiply each power by its bin's number. It goes down from the last bin and adds up the running total, which counts each bin as often as it should. `spectral_moments` is proved to give the same as the products do, for bins numbered below 65,536, and nothing wraps in the result.
- **`bands_from_edges`** turns bin edges into bands: each band starts at an edge and ends before the next one, and edges that don't rise leave it empty. It never panics if there is one more edge than bands, which the code checks when it is compiled.

`bin_power` never panics, and `log_energy` doesn't for up to 14 fractional bits and a log, with its 30 fractional bits, up to 2⁴⁰ in size.

Forty breaks were refused, and so were 11 false contracts. Among the breaks are a band that is one bin short, a tie that goes to the higher bin, a scale that is one bit off, the offset of the log-mel code in place of this one, a mean that is cut to 8 bits and not rounded, and a running total that is added before its bin. The false contracts include a centroid rounded down, a silent frame with levels of 0, and moments of bins past 65,535.

`forward` always ends, and never panics, for the sizes that compile under rustc, whatever the samples, tables and bands are. Two of its sums, a band's energy and the total, are checked for overflow as they are added, and the proof shows that the check never fails: at most 8,193 bins of at most 2³¹ each stay below 2⁴⁵.

As above, the contracts ask that the output array keeps its length, and don't say how close the features are to exact ones. The other half of the file is [below](#statistics-of-a-window).

## Statistics of a window

`QTimeStats` in `int8/features.rs` takes a window of 2 to 16,384 samples, such as a stretch of vibration, and describes it in nine numbers: mean, rms, standard deviation, peak, peak to peak, crest factor, skewness, kurtosis, and how often the signal crosses its mean. For each window length, and for 0 to 14 fractional bits, `forward` is proved to:

- **give the right numbers**, as below,
- **always return**, and never overflow or panic, for any samples at all.

| Output | Proved result |
|---|---|
| `mean`, `peak` | The exact quotient, to nearest with ties up. The peak is the largest distance from the mean |
| `rms`, `stddev`, `crest` | The exact root of the exact ratio, to nearest with ties up. The crest factor is the peak over the standard deviation |
| `peak_to_peak` | Exact |
| `zero_crossings` | The exact number of neighbors of which one is at least the mean and the other is below it |
| `kurtosis` | The excess kurtosis, to nearest. Before that rounding, the ratio is too large by at most about 3 parts in 2³⁰, or too small by at most 1 |
| `skewness` | The skewness, to nearest, with its sign. Before that rounding, its square is too large by at most about 5 parts in 2³⁰, or too small by at most about 3 |

If all samples are the same, there is no spread to divide by, and the standard deviation, crest factor, skewness, kurtosis and number of crossings are 0.

The small errors of the last two are there by design. The terms of their moments take up to 121 bits, so the code keeps the 31 highest bits of each moment and of each product. The proof follows every cut and bounds what they can add up to. This is what it says of the kurtosis, with `scaled` as the value before 3 is taken away:

```
NearKurtosis window frac value =
    let one = 2 ^ frac in
    let second = positive_part (second_moment window) in
    let highest = positive_part (fourth_moment window) in
    (scaled : ℕ) × (value ≡ pos scaled -ℤ pos (3 * one))
        × (0 < scaled → (2 * scaled - 1) * (second * second) * (2 ^ 30 - 1) ^ 3 ≤ 2 * one * highest * 2 ^ 90)
        × (2 * one * highest * (2 ^ 30 - 1) < (2 * scaled + 1) * (second * second) * 2 ^ 30)
```

- **The moments are the textbook's.** For N samples x with the sum S, the code's second moment times N is proved to be the sum of (N x − S)² over the window, and likewise for the third and fourth powers. So they are the central moments, without a rounded mean in them. That the code takes an integer near the mean away first, to keep the numbers small, changes nothing.
- **The ratios have limits.** The fourth moment is at most N times the square of the second, and the square of the third at most N times its cube. That is why both results fit.
- **Two ways to add up.** Processors without a long multiplication, such as the Cortex-M0+, get the sums of the third and fourth powers from 32-bit products of 15-bit halves. Both ways are proved to give the exact sums, and neither overflows. For the cubes it is close: at the worst, two products add up to exactly −2³¹, the lowest 32-bit value.
- **Nothing overflows.** Each of the sums and products on the way, in 32, 64 and 128 bits, is proved to fit, for the largest window of the loudest samples.

Sixty breaks were refused, and so were 12 false contracts. Among the breaks are a moment with the wrong count in it, a 1 in place of the mean, a skewness with the wrong sign, a crossing counted only on the way up, a last sample that is lost if the window's length is odd, and blocks of 17 fourth powers in 64 bits, which overflow. The false contracts include an empty window, 16 fractional bits, and centred sums that are smaller than they can be.

Not proved: that these are the numbers that scipy gives, which is a matter of its code. The definitions here are the usual ones, m₃ / m₂^1.5 for the skewness and m₄ / m₂² − 3 for the kurtosis, with mₖ the mean of (x − mean)ᵏ. The contract states them without fractions or roots, as whole numbers.

## The audio front end

`int8/microfrontend.rs` is a port of the front end that TensorFlow Lite Micro puts before its keyword spotters. It turns a window of audio samples into one int8 feature per channel, in fixed point throughout: a window function, an FFT, a filter bank, a root, noise suppression, gain control, a log, and the scale of the network's input. Each step has a contract, and `QMicroFrontend::process` has one for the whole of it. For any configuration and any samples it is proved to:

- **give exactly the features** that the definition below gives, and leave exactly its state for the next frame,
- **always return**, and never panic, if the FFT has a power of two of at least 4 points, its half and the number of bins fit that, and the window isn't longer than it. For other FFT sizes it panics.

This is one frame, up to the log features:

```
FrontFrame config fft bins bits frame sums noise sums' noise' logs =
    let windowed = windowed_frame config.window.now config.window_shift frame in
    let samples = scaled_frame_16 fft windowed in
    let spectrum = tabulated (kiss_real config.twiddles.now config.super_twiddles.now bits samples) bins in
    let energy = energies config.energy_start config.energy_end 0 spectrum (replicate bins 0) in
    (sums' ≡ renewed (bank_channel config.filter_bank energy) config.filter_bank.num_channels sums)
        × ((magnitudes : List ℕ) × ScaledRoots sums' (auto_scale windowed) magnitudes
            × (noise' ≡ noises_from config.noise_reduction 0 magnitudes noise magnitudes)
            × (logs ≡ map (log_feature config.log_output_scale config.log_correction_bits)
                (over (λ c n. pcan_channel config.pcan_gain_table.now config.pcan_snr_shift n c) (cleaned_from config.noise_reduction 0 magnitudes noise magnitudes) noise')))
```

`noise` and `noise'` are the noise estimates before and after the frame. `process` then maps each log feature to int8 with `feature_8`.

- **The FFT** is a port of kissfft, in 16-bit numbers. `QSignalRfft16::apply` is proved to give in each bin what kissfft's recursion gives: stages of four, and one of two at the bottom if the number of bits is odd, with each rounding and each sum that wraps. The code has no recursion. It loads the samples in the order of their reversed digits, base 4, and works upward in place.
- **The filter bank** gives a channel the sum of its own entry's bins, with the falling weights, and of the next entry's, with the rising ones. A channel past `num_channels` keeps what it had.
- **Entries that point outside** a table or the spectrum count as 0. In C++ they would be read past the end.
- **Overflow is part of the definition.** Some steps can wrap for unusual settings. The contract says where, so it holds for every setting.

The definition was also written out in Python, and compared with the released tinymind-rs 0.6.2, over 1,824 frames in runs of six, with FFTs of 4 to 512 points, and about a third of them with settings drawn at random from wide ranges. All features and noise estimates agreed. That is a test, not a proof. The definition takes the log table from the code, so a wrong entry would be wrong in both.

Forty-seven breaks were refused. Among them are a butterfly with a swapped sign or the wrong twiddle factor, a stage left out, a block of a stage left out, the two ends of the split exchanged, odd and even channels confused in the noise estimate, a sum that isn't handed on to the next channel, an energy or a sample left over from the frame before, and a root that is scaled back by a bit too few. Two more were accepted, and rightly: a threshold moved to where both of its formulas give 64, and a log taken of 1, which is 0 anyway.

Not proved: that the features are those of TensorFlow Lite Micro, as tinymind-rs's documentation says, since its code isn't part of this. Nor is it proved how close the FFT is to the exact transform, or that the tables other than the logarithm's and the twiddles hold the right values. The twiddles [do](#tables-of-cosines), if `build_signal_rfft_twiddles` made them. The logarithm's [does](#the-other-tables-and-what-is-computed-from-them), and `log2` comes within 0.0036 of the true logarithm. The proofs are in [`Signals.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Signals.antt), [`Spectra.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Spectra.antt) and [`Frames.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Frames.antt).

## Finding objects on a grid

A FOMO network ("Faster Objects, More Objects") tells a small camera what is where. It gives each cell of a coarse grid a score for each class, class 0 being the background. `QFomoDecoder` in `int8/fomo.rs` turns those scores into a list of objects: it finds the groups of touching cells of one class, and reports the class, the best score, the size and the center of each. For every grid of up to 255 × 255 cells, 2 to 255 classes, any threshold and any least size, `decode` is proved to:

- **find exactly the groups**, and report them as below,
- **always return**, and never overflow or panic, for any scores at all.

This is the whole of what it finds:

```
Detects threshold least diagonals width most scores before after count =
    let classes = map (class_of threshold) scores in
    (groups : List (ℕ × List ℕ)) × AreGroups classes diagonals width groups
        × (let all = strongest_first (map (detection_of scores classes width) (large_enough least groups)) in
            (count ≡ min (length all) most) × (after ≡ take most all ++ drop count before))
```

- **A cell's class** is the first of its best ones, without the background, or none if that scores less than the threshold.
- **A group** is a cell and every cell that can be reached from it over touching cells of its class. Cells touch at a side, or at a corner too if the decoder is told so. `AreGroups` says that each group has all of those cells and no others, each once, that each cell with a class is in a group, and that the groups come in the order of their first cells.
- **The center** is the mean of the cells' middles, weighted by how far each score is above −128, in 1/256 of a cell, to nearest with halves up. If no cell has any weight, it is the plain mean.
- **The list** has the strongest groups first, and those of the same score in the order of their first cells. If there are more than fit, the weakest are left out. Entries past the count stay as they were.

The code doesn't search by recursion. It keeps the cells it still has to look at on a stack of its own, and clears each cell's class as it puts it there. The definition knows nothing of that. So the proof shows that the search reaches every cell that it should, that it never comes back to one, and three things that a reader has to take on trust otherwise:

- **The stack never overflows.** It has one place for each cell of the grid. The code would silently drop a cell if it were full, but it never is, because no cell is put there twice.
- **The sums never wrap.** They are 32-bit sums that wrap around. The largest that a grid can give, 255⁴, is only 1.5% below 2³².
- **The work space is as good as new.** Its contents from the last call have no influence.

`fomo_to_pixels`, which turns a coordinate into pixels of the input, is proved to give the exact product, to nearest with halves up, or `u32::MAX` if that is larger.

Fifty breaks were refused, and so were 15 false contracts. Among the breaks are a neighbor that runs over into the next row, a cell that isn't cleared, a stack that leaves gaps, a tie that goes to the later class, and a detection put before others of its score. The false contracts include a grid of 256 columns, a cell that touches another two rows away, and equal scores in the other order.

Not proved: that these groups are the objects in the picture. That is up to the network.

## Finding objects with boxes

A detector of the SSD kind proposes thousands of boxes around fixed places, its anchors, and gives each a score for every class. Most of them overlap. `QDetectionPostProcess` in `int8/detection.rs` decodes the boxes and picks the ones to report, as TensorFlow Lite Micro's detection operator does. Unlike nearly everything else that has a contract here, it computes with floats. For any number of anchors, classes and detections that it accepts, `forward` is proved to report exactly what a short definition gives:

```
ensures reports {
    let found = specs.detections self.now.params box_encodings.now (NCB - NC) class_scores.now REGULAR NC (min DPC NB) MAX in
        (out.new.count ≡ length found) × specs.Reports self.now.params box_encodings.now found out.new
}
ensures rest_is_zero { (out.new.count ≤ MAX) × specs.RestIsZero MAX out.new }
```

`detections` has two forms, as the code does:

- **The fast form** scores each anchor by its best class, the first one on a tie. The anchors below the threshold drop out. The rest are put in order, the highest score first and equal ones by anchor. Then comes non-maximum suppression: keep the first, take out all that overlap it by more than the limit, and go on with what is left, until there are `MAX`.
- **The regular form** does that for each class on its own, with at most `DPC` anchors per class, and then ranks all that it found. The best `MAX` stay, and among equal scores the ones found first.

`Reports` says that entry `k` shows finding `k`: its decoded box, its class, and its real score. The entries past the count are zero.

The boxes, their areas, the overlap and the score follow the floating-point operations of the code, one by one, each with its IEEE rounding. The contracts compare them with every NaN counted as the same, since Rattle leaves open which bits a NaN has.

The definition says nothing of how the code gets there, and so the proof shows that none of this changes the result:

- **The sort counts.** It has one bin for each of the 256 scores and moves every anchor once. The definition takes the anchors one score at a time.
- **Boxes are decoded only when needed**, and then kept in the work space. A box from the last call is never used.
- **The largest score of a row** comes from four running maxima, for speed.
- **The suppression counts how many boxes are left**, to stop early.
- **The ranking of the regular form** is kept in two arrays by insertion. One of them holds the anchor and the class as a single 32-bit number.

`forward` always returns, and [never panics](#which-functions-never-panic) for the sizes that it accepts, if a machine word can count the class scores and one more than `MAX`. The count of the boxes that are left never goes below 0, whatever the scores are.

With more than 2³² pairs of an anchor and a column, two of them would share a number. The size check now refuses that, and the contract doesn't need a condition any more. Up to 0.6.3 it had one.

`boxes_always_valid` tells beforehand whether any encoding can give an empty box, so that `forward` doesn't have to look. [Its proof](#boxes-that-are-never-empty) has a section of its own.

Thirty-one breaks were refused, and so were two false contracts. Among the breaks are a box whose height comes from the width's table, an overlap that counts one area twice, a sort that starts with the lowest score, a tie that goes to the later class, a neighbor that the suppression skips, one detection too many per class, a class number subtracted the wrong way around, a box from the last call that is taken for a new one, and an entry past the count that isn't cleared. The false contracts are that the regular form always finds fewer than `MAX`, and that the overlap limit is below 1.

Not proved: that these numbers are those of TensorFlow Lite Micro, whose code isn't part of this, or how close the floats are to real numbers. The proofs are in [`Boxes.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Boxes.antt), [`Ranking.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Ranking.antt), [`Suppressing.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Suppressing.antt), [`Reporting.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Reporting.antt) and [`Selecting.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Selecting.antt).

### Boxes that are never empty

A box is a middle and half a size, and its corners are the middle less the half size and the middle plus it. In floats that can go wrong: next to a large middle, a small half size is rounded away, and the box is empty. `boxes_always_valid` checks a decoder once, on the host. If it says yes, then this is proved for all 256⁴ encodings of every anchor:

```
abbrev pub ValidBox : (box : int8-detection-QDetectionBox) → Type 0
ValidBox box =
    (is_finite box.ymin ≡ true) × (is_finite box.xmin ≡ true) × (is_finite box.ymax ≡ true) × (is_finite box.xmax ≡ true)
        × (lt_fl box.ymin box.ymax ≡ true) × (lt_fl box.xmin box.xmax ≡ true)
```

The box is the one that `decode` is proved to give, with each of its roundings. A yes also means that the overlap limit is above 0 and at most 1. That a no is right isn't proved, and the code says that it may be too careful.

The function looks at only two entries of each table, the first and the last. The proof fills in the rest:

- **What lies between is no worse.** Rounding never changes the order of two numbers, so every half size is between the two outermost ones, and so is every middle. That is so whether a table rises or falls.
- **One step is enough.** The narrowest half size is at least the distance from the largest middle to the next `f32`. Below that middle the steps are no larger. So adding the half size gives at least the next number, and subtracting it at most the one before, whichever way the result is rounded.
- **Nothing overflows**, since the largest middle plus the widest half size is finite.

The contract has one condition, which the function doesn't check: each of the four tables rises or falls from one end to the other. Those that the two builders make are proved to rise, so for them the condition holds:

- **`build_detection_center_table`**, if both scales are from 2⁻³⁰ to 2³⁰ and the zero point is an `int8` number. Every step of the computation keeps the order of two numbers.
- **`build_detection_half_size_table`**, if also the scale of the codes is at most the anchor's size scale, and at least 2⁻³⁰ of it. Here order alone is not enough, since Rattle's contract for `exp` says only how near a result is to the true one, not that a larger input never gives a smaller result. But two codes in a row lie so far apart that these errors can't swap them.

The usual scales, such as 0.1 for the codes and 5 or 10 for the anchors, are well inside these limits. Four breaks were refused: any scale for the middles, middles that fall, any scale for the half sizes, and `exp` of the opposite number. The proof is in [`BoxTables.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/BoxTables.antt).

In 0.7.0 the function said yes to some broken models, and the contract had three conditions because of it. tinymind (C++) had the same two bugs ([#466](https://github.com/danmcleran/tinymind/issues/466)). Both are fixed in tinymind-rs 0.8.0:

| Bug in 0.7.0 | Now |
|---|---|
| With a NaN for the middle of an anchor, it said yes, and every box of that anchor had a NaN in its corners | A middle that isn't finite gives a no, and the contract needs no condition about it |
| A negative size scale gives a table of half sizes that falls. The function took the widest one for the narrowest and said yes, although some boxes were empty | It takes the smaller of the two ends as the narrowest, so the contract allows tables that fall |

The third condition, that no half size is below 0, isn't needed any more either.

Ten breaks were refused, and so were three false contracts. Among the breaks are a distance to the next number that is taken at 0, a last table entry that isn't looked at, a sign that isn't cleared, one axis that isn't checked, the wider end taken for the narrower one, and a middle that isn't tested, as in 0.7.0. The false contracts let the half sizes go up and down, allow an encoding of 128, and turn the box upside down.

The lemmas are in [`BoxSizes.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/BoxSizes.antt).

## Finding anomalies

The module `int8::anomaly` tells how unusual a list of int8 features is. It has three models that give a score, a trainer that learns the first of them on the device, and the error of an autoencoder. Each is proved to give, to the last bit, what a short definition gives.

| Type | Proved result |
|---|---|
| `QKMeansAnomaly` | The least of the scaled squared distances to the centers, with or without a weight per feature, and at most 2³¹ − 1. Centers without an inverse radius don't count |
| `QDiagGaussianAnomaly` | The least over the components of the weighted squared distance to the mean, to nearest, plus the bias |
| `QGaussianAnomaly` | The same with a full covariance: the rows of a triangular matrix times the features, each less its offset, squared, up to 2⁵⁴, and added up |
| `QReconstructionError` | The sum of the squared differences of input and output, each brought to one scale first, or 2⁶⁴ − 1 if it is larger. Its score is the root of the mean, rounded down, up to 65,535 |

For example, this is the whole of the last model's definition, but for the sum over a row:

```
gaussian_score xs (triangle ∷ triangles) (offset ∷ offsets) (shift ∷ shifts) (bias ∷ biases) =
    lesser (pos (halved_to_nearest (whitened xs 0 triangle offset) shift) +ℤ bias) (gaussian_score xs triangles offsets shifts biases)
```

- **They always return and never panic**, for any features and any model, with up to 65,536 features, or 255 for the full covariance. Those are the sizes that compile under rustc.
- **Shortcuts that change nothing.** The full covariance can be scored one row or two rows at a time, and its squares can be made from 32-bit halves. All four ways are proved to give the same score.
- **For more than 2³² values**, the autoencoder's score halves the sum and the count until the count fits 32 bits. The contract says so, and that the score is exact for fewer.

The trainer, `QKMeansAnomalyTrainer`, learns the first model from a stream of samples:

- **`learn`** takes the first samples as centers, one each. After that it moves the nearest center, the first one on a tie, toward the sample by their difference over the number of samples it has had, up to a limit, to nearest with halves away from zero. No other center moves. From a center's ninth sample on, it also adds up each feature's squared residual.
- **`calibrate`** freezes the centers, rounds them to int8, and sets the feature weights at its first call: 256 times the mean variance over the feature's own, rounded and held between 1 and 65,535. Since 0.9.0 a variance counts as at least 1/12, which is that of rounding to int8, so a feature that never varied no longer gets the largest weight. A theorem of its own (`never_zero` in `proofs/Anomalies.antt`) shows that no weight is divided by 0, for sums that `learn` leaves: the loop before the division halves at most 9 times, and not at all up to 2<sup>23</sup> samples. Then it adds each sample's distance to the nearest center, and sets that center's inverse radius from the mean so far.
- **The sums never overflow.** The trainer stops adding after a fixed number of samples, and the proof shows that up to there no 64-bit sum wraps. That is proved from one call to the next, so for a stream of any length.

Thirty-one breaks were refused, and so were three false contracts. Among the breaks are a tie that goes to the later center, a radius that is rounded down, a center that is cut to 8 bits and not rounded, the last entry of a triangle's row left out, one row's offset used for two, a square capped one bit too early, a residual counted from the eighth sample on, and a count that goes past its limit. The false contracts include sums that hold for 2³² samples.

Not proved: that the scores find what is unusual, or that the models fit their data. Nor is it proved how close the scores come to those on real numbers. The proofs are in [`Anomalies.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Anomalies.antt).

## Test-time adaptation

The module `int8::tta` lets a network adjust to a drifting sensor. For each channel of a convolution, it tracks the mean and the variance of the sums that the layer adds up, and moves the channel's bias and scale so that both come back to what they were on clean data. It uses no floating point. For each of the three kinds of layer that it takes (`QConv2DPerChannel`, `QDepthwiseConv2D` and `QPointwiseConv2DPerChannel`), it is proved to give, to the last bit, what short definitions give.

| Function | Proved result |
|---|---|
| `QTtaCalibrator::observe` | The running average of each channel's mean and variance over the clean frames, each step rounded to nearest |
| `QTtaAdapter::observe` | The running mean and variance, moved by 2⁻ᵐ of the way to those of the new frame, for the momentum shift m |
| `QTtaAdapter::update` | Each channel's new scale and bias, from its source ones, the targets and the running statistics |
| `new`, `reset`, `scale_q16`, `momentum_shift` | The source parameters and the targets, held to what a channel can have, and the scale that `update` uses |

This is what one frame does to a channel's running mean and variance:

```
tracked statistics momentum mean variance =
    let seen = statistics (shifted_down mean 16) in
    (blended seen.0 mean momentum , blended seen.1 variance momentum)
```

- **The sums are the layer's own.** The adapter doesn't run the layer. It adds up a pixel's products by itself, from the input as it lies in memory. That is proved to give the same window sums that the contracts of the three layers use, with the same padding, for every stride and size. The sum wraps to 32 bits before the bias is added, and the result is held within 32 bits.
- **Every `STEP`-th pixel is used**, row by row from the first one on, and no other. There can be up to 2³¹ of them, which the code checks.
- **The scale** is the root of the target variance over the running one, rounded down, in 16 fractional bits, and held between 1/16 and 8. Before the division, both variances are halved until the target is below 2³⁰, and the contract has that too. A target of 0 or less leaves the channel as it was.
- **The multiplier** is the source one times the scale. It is brought back to 31 bits, with the rounding of each step, and the shift changes to match. If the shift would be over 31, the multiplier becomes 0.
- **Everything returns** and never panics: `update` always, and `new`, `reset` and both `observe` functions if `STEP` leaves from 2 to 2³¹ pixels, the output has the size that the input gives, and the input fits the address space. The crate refuses to compile anything else but the last.

**The variance is within two units of the exact one**, that is within 2/256, however far the mean is from the center that the code measures from. That is a second contract of the statistics, `near`. It says so without a division, for `count` deviations with the sum `sum` and the sum of squares `total`:

```
NearVariance total sum count variance =
    let exact = (pos (count * total) -ℤ sum *ℤ sum) *ℤ pos 256 in
    let unit = pos (count * count) in
    variance <ℤ pos (2 ^ 63 - 1)
        → (exact ≤ℤ (variance +ℤ pos 2) *ℤ unit) × ((variance -ℤ pos 2) *ℤ unit ≤ℤ exact)
```

A variance that doesn't fit is given as `i64::MAX`, and that one value is left out here. The squares can add up to more than 2⁶⁴. The code counts how often they do, and takes the square of the mean off with a long division, which is proved exact.

This is new in tinymind-rs 0.6.3. Up to 0.6.2 the variance could come out as 0 or as `i64::MIN`, and the contract here described that as it was. The [ledger](https://github.com/danmcleran/tinymind-rattle/blob/main/upstream/README.md) has the history.

**The layers are generic in the two `observe` functions.** So their contract says that they return, without a panic, if the layer's own sum over a window does, for each pixel of the output. That sum does if the end of the window fits a machine word, for the two convolutions, and always for the pointwise one. A lemma, `windows_return`, shows that every window of an output of the right size does.

For the code as it was in 0.6.2, 53 breaks and three false contracts were refused. Among the breaks are a stride or a padding taken from the other axis, a depthwise layer that reads the first channel, a first pixel that is skipped, a shift that doesn't follow the multiplier, an average that starts around the wrong center, and an `update` that skips the last channel. [For 0.6.3](#the-move-to-tinymind-rs-063) there were more.

Not proved: that adapting makes a network's answers better, or that a clean stream leaves the layer as it was. The proofs are in [`Adapting.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Adapting.antt) and [`Variance.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Variance.antt).

## Attention

`int8/attention.rs` has five self-attention layers: linear attention, the same with several heads, softmax attention, and a causal form of each kind that takes one token at a time. Each is proved to give, to the last bit, what a short definition gives. The definitions are built from three kinds of sum. For linear attention, one head is:

```
linear_attention head size input =
    let project = λ index requantizer. map (projected size head.input_zero_point (the weights and biases at index) requantizer) input in
    let table = key_values head.kv_requantizer head.k_zero_point head.v_zero_point size (project 1 head.k_requantizer) (project 2 head.v_requantizer) in
    map (times_columns head.output_requantizer head.q_zero_point head.kv_zero_point size table) (project 0 head.q_requantizer)
```

This leaves out how weights, biases and requantizers are looked up. `projected` multiplies one input row by a weight matrix and adds the bias. `key_values` multiplies the keys' columns by the values' columns. `times_columns` multiplies a query row by the columns of that table. Each entry is one sum of products, each factor less its zero point, passed through the layer's requantizer.

- **Linear attention.** `QAttention1D` gives `linear_attention`, for up to 2⁴⁷ rows. The entries of the table are the exact sums, clamped to 32 bits.
- **Several heads.** `QMultiHeadLinearAttention1D` gives the rows of its heads side by side, in order, each head being `linear_attention` of the same input. So no head writes over another's part.
- **Softmax attention.** `QAttentionSoftmax1D` scores each query against each key, turns each row of scores into weights, and gives each row of weights times the values' columns. The weights come from `lut_softmax`: the table's entry for each score, counted down from the row's greatest, over the sum of these entries, in steps of 1/256 and rounded to nearest. If the sum isn't above 0, each weight is the zero point.
- **Linear attention, causal.** `QCausalAttention1D` keeps a table of running sums. A step adds the products of the token's key and value to it, each sum clamped to 32 bits as it goes, and then gives the token's row from the rescaled table. `forward` is proved to start from zeros and to give, for each token, the row from the table that holds this token and those before it, however long the sequence is.
- **Softmax attention, causal.** `QCausalAttentionSoftmax1D` keeps the keys and values in a cache of `MAX` rows. `forward` starts from an empty cache, and each token attends to itself and to the tokens before it:

```
decoder_rows layer size keys values [] = []
decoder_rows layer size keys values (x ∷ input) =
    decoder_row layer size (keys ++ [ decoder_key layer size x ]) (values ++ [ decoder_value layer size x ]) x
        ∷ decoder_rows layer size (keys ++ [ decoder_key layer size x ]) (values ++ [ decoder_value layer size x ]) input
```

A single `step` is proved for a full cache too: the cache then stays as it is, and the token is scored against the `MAX` rows in it. The scores and weights that earlier tokens left further on in the scratch rows are never read.

Because the later rows of `input` don't occur in a token's part of either causal definition, a token's row can't depend on what comes after it.

Forty-seven breaks were refused, and so were ten false contracts. Among the breaks are keys and values swapped, a table that is transposed, a head that is placed one off or left out, a greatest score that starts at 0, a half that isn't added before the division, running sums that wrap or start again, a state or a cache that isn't reset, a token that isn't remembered, and scores of earlier tokens that are read again.

Not proved: how close the layers come to attention on real numbers, or that the table holds the values of `exp`. The contracts ask for at most 2⁴⁷ rows and columns, so that the 64-bit sums can't overflow. The sums that make a row of scores or of the output are held within 32 bits. Up to tinymind-rs 0.4.12 they wrapped, which took more than 33,025 products in one sum. All five layers are proved to return, and [never to panic](#which-functions-never-panic).

## Cross-attention

In cross-attention, the rows of one sequence, the decoder, attend to the rows of another, the memory. `int8/cross_attention.rs` has two such layers, with the memory's keys and values worked out once, in `prefill`, and then used for each decoder row, in `query`. Both are proved, to the last bit, against definitions built from [the same sums](#attention) as self-attention:

```
cross_table layer size memory =
    key_values layer.kv_requantizer layer.k_zero_point layer.v_zero_point size
        (map (cross_key layer size) memory) (map (cross_value layer size) memory)

cross_row layer size table x =
    times_columns layer.output_requantizer layer.q_zero_point layer.kv_zero_point size table (cross_query layer size x)
```

- **Linear cross-attention.** `prefill` of `QCrossAttention1D` gives the keys, the values and `cross_table`. `query` gives `cross_row` for any table that it is handed. `forward` puts them together: each output row is `cross_row` of its decoder row and the memory's table.
- **Softmax cross-attention.** `prefill` of `QCrossAttentionSoftmax1D` leaves exactly the memory's keys and values in the cache, one row each, whatever the cache held before. `query` gives the scores, the weights and the output for a cache that is full or only partly filled. What earlier decoder rows left in the score and weight rows is never read. In `forward`, each output row is `memory_row` of its decoder row and the memory's keys and values.
- **Two zero points.** The memory's rows are projected with one input zero point, and the decoder's with the other.
- **No decoder row sees another.** The definition of an output row names only the memory and its own decoder row.
- **An empty cache** gives the output requantizer's value of 0, as the comment in the code says. That is the theorem `empty_memory`, in [`Attending.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Attending.antt).

Forty breaks were refused, and so were thirteen false contracts. Among the breaks are keys and values swapped, a projection with another one's weights, bias or requantizer, the decoder's zero point for the memory, a cache that isn't reset or gets each row twice, scores against the values, and weights of an earlier row that are summed again. The false contracts include a table that is transposed, a decoder that attends to itself, and a cache longer than its rows. Six more tries were refused only because a fact that the proof names had gone, or over a side condition of the proof, so they don't count here.

The limits are those of self-attention: up to 2⁴⁷ rows and columns, and nothing about how close the layers come to attention on real numbers. tinymind-rs refuses a dimension of 0, or more than 65,793 inputs to a projection, when it is compiled. In the copy here those checks are ordinary assertions, and [the layers never panic](#which-functions-never-panic) if they hold. As in [the recurrent cells](#the-int8-lstm-and-gru-cells), what is said of `forward`'s output asks that the output array have as many rows after the call as before, which always holds for a Rust array.

## From real scales to integer settings

An int8 layer computes with integers only. Its multipliers, shifts and codes are made beforehand from real numbers, by the builders in the modules `int8::calibration` and `int16x8::calibration`. Every builder there has a contract. It says which operations give the result, in which order, and with which rounding.

At the bottom is **`quantize_multiplier`**, which writes a ratio as an integer and a shift, so that `multiplier / 2^(31 + shift)` is near the ratio. For every `f64`, the multiplier is the ratio's mantissa times 2³¹, rounded once to the nearest integer. A ratio too small for a shift of 31 gives 0, one that is too large gets a shift of -31, and an infinity the largest multiplier. The code takes the float apart by its bits, also the subnormal ones. The proof goes from there to the number that the bits stand for.

What stands on it:

- **`build_requantizer`, `build_rescaler`, `build_mul_requantizer` and `build_add`** give the settings of a layer from its scales. The products and quotients are taken in `f64`, and the zero points and limits are held to the `int8` range.
- **`RangeObserver`** keeps the smallest and the largest value that it has seen, starting from the first one. Once it has seen a NaN, both are NaN.
- **`affine_params_symmetric`, `affine_params_asymmetric` and `per_channel_symmetric_scales`** turn a range into a scale and a zero point, and **`quantize`** and **`dequantize`** use them for one value.
- **`build_lstm_params`, `build_gru_params` and `quantize_gate_biases`** give the settings of the int8 LSTM and GRU cells, for each gate from its own weight scale.
- **`build_selective_gate_params`** gives those of the state-space layer's input gate, with multipliers of either sign.
- **`quantize_int4_per_channel`** gives each row its scale, the largest weight over 7, or 1 for a row of zeros, and each weight its code from -7 to 7.
- **`quantize_layer_norm_gamma`, `quantize_layer_norm_beta`, `quantize_layer_norm_epsilon` and `build_layer_norm_output_params`** give the settings of the layer norm. The first two fill as much of the output as both slices cover.
- **`build_band_edges_from_hz`** gives the first FFT bin at or above each frequency, and **`build_detection_center_table`** the box centre for each code.
- **The int16 `build_requantizer`, `build_add` and `build_softmax`** do for int16 layers what their namesakes do for int8. **`build_sigmoid_int16_params` and `build_tanh_int16_params`** keep a scale that is near enough to a power of two as an exact multiplier, and else double the multiplier until it is large.
- **`build_batch_norm_params`** gives each channel of a batch norm its multiplier, shift and bias, and **`build_reconstruction_error`** the setting of an autoencoder's error, or an error if a scale isn't positive and finite or the multiplier is out of range.
- **`build_affine_to_qvalue_int_params` and `build_qvalue_to_affine_int_params`** give the settings that take int8 codes to a Q format and back.

**Builders with `exp`, `cos` and their like.** These make tables, or settings that need a root, a logarithm or a power:

- **The int8 and int16 `build_sigmoid_lut` and `build_tanh_lut`**. For int8, each of the 256 entries is the curve at the input that its code stands for. For int16, each of the 513 knots also makes up for half of what a straight line to the next knot is off by midway.
- **`build_softmax`, `build_softmax_exp_lut` and `attention_inv_sqrt`** for the softmax and attention layers, and **`build_detection_half_size_table`** for the size of a box. That one and the table of centres [are proved to rise](#boxes-that-are-never-empty).
- **`build_hann_window`**, which for one sample is 1.0 since 0.7.0, **`build_dct_matrix` and `build_signal_rfft_twiddles`** for the audio front end, and **`hz_to_mel`, `mel_to_hz` and `mel_filter_weight`** for the triangles of the mel scale. How near the first three come to the real numbers is [proved below](#tables-of-cosines).

- **`build_softmax_luts`, `build_softmax_micro_luts` and `build_sigmoid_int16_table`** for the int16 softmax and sigmoid. The first two are the same definition, once in `f64` and once in `f32`.
- **`build_fft_twiddles`** for `QFft1D`, [near the real cosines and sines](#tables-of-cosines) too, and **`sinusoidal_positional_table`** for the positions of a sequence, which leaves alone what lies past its last row.

Their contracts say which entry holds which value, with every operation and rounding in order. They speak of `exp`, `cos` and so on as Rattle's own library computes them. With rustc, tinymind-rs calls the platform's math library, whose last bit may differ, and then an entry may too.

**The last ones** search, or build a whole model:

- **`detection_score_threshold`** gives the lowest code whose score passes, or 128 if none does.
- **`fold_batch_norm`** scales each filter's weights and moves its bias. If the weights don't divide evenly among the filters, or a filter's factor, mean or beta isn't finite, it gives an error and changes nothing. It is proved that it refuses nothing else.
- **`build_ssm_params`** gives the settings of the state-space layer, for each channel from its own coefficients.
- **`build_log_spaced_band_edges`** gives edges that grow by a constant factor. Two more facts are proved about them, for every choice of bins: the first and the last edge are the ones asked for, and each edge is above the one before it, so no band is empty.
- **`build_mel_filterbank`** gives for each band the first bin with a weight above 0, the number of bins up to the last such one, and the weights in between, band after band. It gives an error if they don't fit. It takes at most 65,535 bins, and it is proved that 16 bits then hold each start and length. Up to 0.6.3 it took more, and cut them to 16 bits ([#463](https://github.com/danmcleran/tinymind/issues/463)).
- **`build_diag_gaussian_anomaly` and `build_gaussian_anomaly`** give the settings of the two Gaussian scores. The second one factors each covariance matrix by Cholesky's method, inverts the factor, and finds the largest power of two that keeps the inverse within 16 bits. It gives an error if a pivot isn't a positive finite number, no power fits, or an offset isn't finite before it is rounded. Both refuse a fit whose scale isn't a positive finite number, or that has a weight that is negative, infinite or a NaN. The first one also refuses a mean that isn't finite on the grid, a variance that isn't positive and finite once it is floored, and a NaN for the least variance. The contracts say exactly when a fit is refused. In 0.7.0 both gave tables for some of these, such as a NaN for a weight.

The contract of `build_gaussian_anomaly` spells out each step of the factorization and the inversion, with its rounding. It doesn't say that the factor times its transpose is near the covariance matrix.

The definitions, such as `multiplier_of`, are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt), and the lemmas in [`Calibrating.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Calibrating.antt) and [`Curving.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Curving.antt). Those for the last builders are in `Tabling.antt`, `Spacing.antt`, `Filtering.antt`, `Factoring.antt` and `Refusing.antt`, next to them. Floats are compared up to a NaN's bits, as in [the conversions](#the-same-through-floating-point).

Seventy-seven breaks were refused, among them an exponent that is one off, a mask that drops a bit of the exponent, an infinity that loses its sign, a product taken in `f32` instead of `f64`, a gate that takes the other tensor's scale, a frequency that is divided by itself instead of the sample rate, a 4-bit scale for 8 instead of 7, a smallest epsilon of 0, a table that starts one code late, a window whose period is one too short, twiddles that turn the wrong way, a multiplier that is multiplied by four where it should be doubled, a band edge that isn't pushed past the one before it, a filter's band that is one bin short, an inverse that divides by the wrong corner, and a component that takes the first one's weight. Seventeen more were refused only because they changed the names that the proof uses, which shows nothing.

**What is refused.** Since 0.9.0 the builders that take a scale or a range give a `CalibrationError` for one that fits nothing, such as a scale that isn't a positive finite number, a range with a NaN, or a smallest code above the largest. Before, such a value often gave a layer whose output never changes. The contracts say exactly when a builder refuses, and what it gives otherwise. Which argument the error names isn't proved.

**A whole layer.** `build_dense`, new in 0.9.0, turns the real weights and biases of a trained dense layer into an int8 one. Its contract gives every number of the result:

```
scale of output o  = the larger of (its largest |weight| / 127) and (|its bias| / (input scale * 2^30)), or 1 if that is 0
weight             = the weight over that scale, rounded, from -127 to 127
bias               = the bias over (input scale * that scale), rounded, within 32 bits
requantizer        = what build_requantizer gives for the three scales
```

Each operation has the format and the order of the code. It is also proved when `build_dense` refuses: exactly if one of the two scales isn't a positive finite number, a zero point isn't an int8 code, the limits are the wrong way round, a weight or a bias isn't finite, or the scale of an output isn't, as for a bias that is far too large. It isn't proved how close the int8 layer comes to the real one. The lemmas are in [`Denses.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Denses.antt).

Not proved: how far a scale, a setting or a table is from the exact real numbers, but for the tables of the next section, or that a layer with these settings is close to the one with real weights.

### Tables of cosines

The contracts above say how a table is computed, float by float. For the four builders that take cosines and sines, a second clause, `near`, says how far the entries are from the real functions. These are the real `cos`, `sin`, π and square root of AnTT's library of real numbers, with no rounding in them:

```
abbrev pub IsFifteen : (y : ℝ) (entry : ℤ) → Type 0
IsFifteen y entry =
    (value entry - whole 32768 * y ≤± rat (501 // 1000)) ⊎ ((entry ≡ pos 32767) × (whole 32767 ≤ whole 32768 * y))
```

An entry is within 0.501 of 32768 times the real number, or it is 32767 and the real number needs at least that. No table can do better than 0.5, so an entry is the nearest integer, except next to a tie.

| Builder | Entry | Proved for |
|---|---|---|
| `build_fft_twiddles` | cos(2πk/N) and −sin(2πk/N) | N up to 2³² |
| `build_hann_window` | ½ − ½ cos(2πk/P), where P is N for a periodic window and N − 1 for a symmetric one | more than one sample, up to 2³² |
| `build_dct_matrix` | √(1/B) cos(π(2b + 1)c / 2B), with 2 for the 1 under the root from the second row on | no more rows than bands, and up to 65,536 bands |
| `build_signal_rfft_twiddles` | cos and −sin of 2πi/H, and of π((i + 1)/H + ½) | H up to 2³² |

The last one works with 32767 to the unit, as kissfft does, so nothing is held there, and an entry is within 0.501 of 32767 times the real number.

**How the proof goes.** Rattle's library promises that a computed cosine is near the real cosine of the angle that it was given. That angle isn't the real one: π is rounded to a float, and so is every step after it. The proof adds up these errors. A cosine changes by no more than its angle does, so the computed one stays within 2⁻³⁰ of the real one, and the rounding to an integer adds its half. For the discrete cosine transform the angle grows with the number of bands, which is why there is a limit on them, and the float's square root is compared with the real one.

With rustc, tinymind-rs calls the platform's math library. Its cosines and sines need not equal Rattle's to the last bit for this: the argument uses only that they are as near as Rattle's contract asks. Whether they are is up to that library.

Ten breaks were refused, one in the code and nine in the contracts: a sine without its minus, an angle for half the points, a symmetric window with the angle of a periodic one, a window of one sample, the second twiddles with the angles of the first, an entry past the end, a row and a band swapped, two rows more than bands, any number of bands, and a phase that leaves out the half.

The proofs are in [`Waves.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Waves.antt), and the real functions in [`Functions.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Functions.antt).

Not proved: how near the tables of `exp` that depend on a scale come to the real `exp`, or those of `sinusoidal_positional_table`, which are floats.

## Training int8 layers

With the module `int8::train`, a device can train an int8 layer in place. The weights stay `i8` and the biases `i32`. The deltas and the learning rate are Q values, and so are the scales that translate between the two. All of it now has contracts, for any size and every valid Q format, wrapping or saturating. For the dense, the pointwise, the standard and the depthwise convolution layers, `QDense`, `QPointwiseConv2D`, `QConv2D`, their per-channel forms and `QDepthwiseConv2D`, these are the three steps:

- **`input_deltas`** hands the deltas back to the layer before. Each input's delta is the sum over the outputs of the output's delta times its weight's scale, rounded, times the weight. The sum is exact, and is limited to the format once, at the end. With `accumulate`, the old delta is part of that sum. In a convolution an input gets a share from every output whose window covers it, for any kernel, strides and padding, and a tap in the padding gives nothing.
- **`update_biases`** adds up each output's deltas over the pixels, limits the sum to the format, multiplies it by the learning rate, and moves the bias by that step in the bias's own units, rounded to the nearest integer.
- **`update_weights`** does the same for each weight, with the sum over the pixels of the delta times what the weight reads, less the zero point. It steps the listed outputs only, or all of them without a list, and one that is listed twice is stepped twice. A weight stays from -127 to 127.

The new weights are this, where `gradient_of` is that sum:

```
descended bits frac rate sum = saturated bits (nearest frac (rate *ℤ saturated bits sum))
int8_weight_after frac weight step factor = clipped (negsuc 126) (pos 127) (weight +ℤ nearest (2 * frac) (step *ℤ factor))
```

`nearest` rounds ties away from zero, and `negsuc 126` is -127.

**The pools** have no weights, so `input_deltas` is all there is. `QMaxPool2D` hands an output's whole delta to the first input of its window, row by row, that is equal to the output. `QAvgPool2D` divides the delta by the number of taps of the window that lie in the plane, rounding toward zero, and gives each of those inputs that share. `QGlobalAvgPool2D` does so with the whole plane as its window. Windows may overlap, and an input then gets the exact sum of what all of them give it, limited once.

**Two ways to add, one result.** `input_deltas` and `update_weights` first look at the largest deltas. If no sum can leave the format, they add up in the format itself, which is fast on a small processor. Else they add up in 64 bits. The contracts don't mention that choice. So they say that both ways give the same result, and that the check in front of them, `deltas_fit`, `steps_fit` or `pool_deltas_fit`, never lets the fast one run where it would wrap.

**Limits.** In the 64-bit sum, one scaled delta is held within 2⁶² / 128 / the number of outputs, so that the sum can't wrap. The definition, `held_product`, has that limit in it. An output plane may hold at most 2²⁴ pixels for `update_weights` and for the pointwise `update_biases`, and a pool's window at most 2³¹ - 1 taps. tinymind-rs checks both when it compiles. The pools' contracts ask that every delta that comes in lies in the range of its format, as each value of a Q type does.

Also proved, in every valid Q format: `add_deltas`, which adds the deltas of a tensor that feeds several layers. The three functions that mask the deltas of outputs on their clamp are proved for floats too. They zero exactly those deltas, and leave the others as they were.

For the dense and pointwise layers and the parts that all layers share, 46 breaks were refused, and so were eight false contracts. Among the breaks are a tie that is rounded toward zero, a check that allows a learning rate above 1 or forgets the old deltas, the fast arithmetic where it doesn't fit, a delta that is added without its scale, a zero point that is ignored, a bias step that starts at the second pixel, a listed channel one past the end, and a mask that looks at one bound only. The false contracts include a weight that reaches -128 and a gradient without the zero point.

For the convolutions with a kernel, the depthwise layer and the pools, another 55 breaks were refused, and another eight false contracts. Among the breaks are kernel axes or strides that are swapped, the bottom padding in place of the top, a loop that reads the first filter only, the fast arithmetic whether it fits or not, a check that overlooks the old deltas, an average over one tap too many, and a max pool that gives its delta to every input up to the output's value. The false contracts include one that reads the padding as 0 in place of the zero point, and one that divides an average by the whole window at the plane's edge.

### Float deltas

The deltas may also be `f32` or `f64`. The arithmetic that the steps are made of has contracts for them too: a delta times an integer, a sum of deltas, a delta that goes back through a weight, and an empty sum. Each says which operations give the result, in which order, each rounded once.

`round_product` is the one with something to prove. It turns a step into a parameter's own units, by rounding the product of two floats to the nearest whole number, ties away from zero, held to 2^30 in size. The code compares with both limits, adds the largest float below one half, and takes the size of a negative number first. The contract says only this, for every pair of `f32` or `f64` values:

```
float_nearest f x = clipped (negsuc 1073741823) (pos 1073741824) (to_signed 31 (to_whole ties_away f x))
```

So an infinite product gives the limit, and a NaN gives 0. The proof, `held_half`, builds on the one about [rounding](#rounding-an-f32-to-the-nearest-whole-number).

Twelve breaks were refused. Ten of them for a reason that counts, among them a plain one half, the next smaller float, a limit that is one lower, a negative step that turns positive, and a product that is taken in another order. The other two were refused only because they changed the names that the proof uses, which shows nothing.

**The whole steps** have contracts too: `input_deltas`, `update_biases` and `update_weights` of every layer above, and `input_deltas` of the three pools, for any size and for `f32` as for `f64`. A sum of floats depends on the order it is formed in, so these contracts give the order. An input's delta starts from its old value, or from 0 without `accumulate`. Then the outputs add to it one after another: row by row, then column by column, then filter by filter, and for each of them the taps of its kernel or window that lie on the input, in the same order. Each operation is that of IEEE 754, rounded once:

```
float_filter_back f on read scaled =
    fold_placed (λ kh taps. fold_placed (λ kw tap sum. cond (on kh kw) (float_add f sum (float_mul f scaled (of_int f (read tap)))) sum) 0 taps)
```

This is what one output gives to one input's delta, `sum`. `scaled` is the output's delta times its filter's scale, and `on` says which taps lie on the input. An output whose delta is 0 is left out, which matters if its scale is infinite or a NaN.

- **`update_weights`** forms each weight's gradient this way, pixel by pixel, and `update_biases` each bias's sum. The new weight is rounded and held from -127 to 127 as above, so an infinite gradient or a NaN never leaves a weight outside.
- **`QAvgPool2D`** divides an output's delta by the number of taps of its window that lie in the plane, before it adds it. `QMaxPool2D` adds the whole delta at the first maximum of the window.
- **`deltas_fit`, `steps_fit` and `pool_deltas_fit`** always answer yes for a float, so the loop in 64 bits is never entered.

A float is taken as its format holds it, with every NaN made the same one. So the contracts tell whether a result is a NaN, but not which bits it has.

For the convolutions, the depthwise layer and the pools, 11 more changes were tried, six of them false contracts and five of them breaks in the code. All were refused for a reason that counts. Among the false contracts are top and left padding swapped, an average that divides by the whole window at the plane's edge, and a max pool whose sum has its two numbers in the other order. Among the breaks are a row and a column that are swapped, one tap too many, a delta that is multiplied by itself in place of its scale, and an output that is left out because its scale is 0 and not its delta. For the arithmetic and the updates, two more false contracts were refused.

Not proved: that the deltas are the derivatives of a loss, that a float sum is near the exact one, or that training makes a network any better.

## The trainable network and its inference copy

tinymind-rs trains a network with `MultilayerPerceptron` and runs it, without the training state, as an `InferencePerceptron`, which `to_inference` makes. Since 0.9.0 both are names for a [stack of layers](#training-the-stacks-of-layers), `NeuralNetwork` and `InferenceNetwork`, with one hidden layer. Both have contracts, for any number of inputs, hidden neurons and outputs, and for any number type and activations.

Each forward pass is proved to give what one definition says, `NetworkGives` in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt). A neuron's output is the activation of its bias's weight times one, plus the sum of each input times its weight, which starts from zero and is added up in order. The output layer's inputs are the hidden layer's outputs. The definition fixes the order of the operations, because in fixed point a different order can give a different result.

**There has to be a 1.** In a format without integer bits, such as Q1.15, 1 can't be represented. Up to 0.6.3 it wrapped to -1 there, and each network that multiplies a bias by one added it with the wrong sign, in the code and so in the definition here. Now `one` is proved to be exactly 1, and such a format is refused for these networks ([#457](https://github.com/danmcleran/tinymind/issues/457)).

- `InferencePerceptron::feed_forward` gives those outputs for its weights.
- `MultilayerPerceptron::feed_forward` stores them, and leaves every weight as it was. `learned_values` reads them. `evaluate`, which stores nothing, returns them too.
- `to_inference` copies exactly the weights.

**They agree.** The theorem `same_network`, in [`Networks.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Networks.antt), says that outputs that meet this definition for the same weights and inputs are equal. So the inference copy gives the trainable network's outputs, bit for bit. It asks one thing of the number type and of the activations: the same operands always give the same result.

That holds for the Q formats' addition, multiplication, zero and one, whose contracts now say exactly what they give. It also holds for `Linear` and, in the Q formats, for `Tanh` and `Sigmoid`, whose [tables](#the-tables-of-tanh-and-sigmoid) are proved too. And it holds for [`Relu`](#relu) in the Q formats. So for a fixed-point network with these activations nothing is assumed. [`Instances.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Instances.antt) says so for `Tanh` and for `Sigmoid` in each of the six formats, with the very contracts that the code's impls have. For `f32` and `f64` it is assumed throughout, `Relu` included.

Twenty breaks were refused, among them a weight that is always the first neuron's, a gradient read for a weight, inputs that are never loaded, a sum that forgets what came before, an activation of the sum without its bias, the hidden layer's activation in the output layer, a bias output of zero, and a one that is two.

How it trains is in [a later section](#training-the-feed-forward-network).

## The tables of Tanh and Sigmoid

In a Q format, `Tanh` and `Sigmoid` read a table of 96 values, for the inputs from -6 to 5.875 in steps of 1/8, and interpolate between them. One function, `lookup`, does it for every format and table. Its contract gives the exact result for every input:

```
on_table bits up frac table x =
    let step = 2 ^ (frac - 3) in
    let at = positive_part (x +ℤ pos (6 * 2 ^ frac)) in
    let low = table_entry bits table (at / step) in
    let high = table_entry bits table (at / step + 1) in
    cond (leb 95 (at / step)) (table_entry bits table 95)
        (low +ℤ floor_div ((high -ℤ low) *ℤ pos (at % step) +ℤ pos (cond up (step / 2) 0)) step)
```

Here `x` is the raw input, and `at` counts from -6. Below that the result is the first entry, and from 5.875 on the last. In between it is as far from one entry to the next as the input is, rounded down, or in the formats that round up, to nearest with ties up.

The code computes `y0 + (y1 - y0) * ((x - x0) / (x1 - x0))` in the format itself, which rounds after the division and after the product, and could wrap or saturate at each step. The proof shows that none of that happens: the division is always exact, and nothing leaves the format. For that it asks that no entry is less than the one before, and that neighbors aren't too far apart, which is checked for each table.

`Tanh::activate` and `Sigmoid::activate` have this as their contract for all six formats that have tables: Q16.16 and Q8.8, each wrapping, saturating, or rounding up. Three things follow, in [`Tables.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Tables.antt):

- The same input always gives the same result, which is what the network theorems above and below ask for.
- A larger input never gives a smaller output.
- `Tanh` stays between -1 and 1, and `Sigmoid` between 0 and 1.

Fifteen breaks were refused, among them a table that starts at -5, knots 1/4 apart, the last stretch one entry early, the next entry for an input on a knot, the two entries swapped, a distance taken from the wrong end, the product taken before the quotient, and a sigmoid that reads the tanh table.

Besides contracts, two things in the copy differ from tinymind-rs here. The number of fractional bits, a constant of a private trait, is a function, because a trait's constant can't be used in a contract. And `linear_interpolation` compares two inputs by their raw values rather than with `==`, about which Rattle assumes nothing in generic code. The formats derive `==`, so it does the same.

For `f32` and `f64` there are no tables. There, `Tanh` is proved to give the [`tanh`](#from-real-scales-to-integer-settings) of Rattle's library, `Sigmoid` to give 1 / (1 + exp(-x)) in that order, with each operation rounded once, and both slopes to be formed from the output as the C++ does. Four breaks of these were refused: `exp` in place of `tanh`, a sigmoid of -x, and two wrong slopes.

That the entries are right, and how close the results come to the real functions, is in the next two sections.

### The entries are the values of the functions

The definitions above take the entries of the tables from the code. That those entries are right is a theorem of its own, about the real functions, for all six tables of `lut.rs`: tanh, the sigmoid and `exp`, each in Q16.16 and Q8.8.

Every entry is the function's value at its input, times 65,536 or 256, without what is after the point:

```
tanh x = (exp x - exp (neg x)) * inv (exp x + exp (neg x))
sigmoid x = inv (𝟙 + exp (neg x))
table_input index = whole index * rat (1 // 8) - whole 6

tanh_q8_8_entries : (index : ℕ) → index < 96 → IsCut 256 (tanh (table_input index)) (table_entry 16 lut-TANH_Q8_8 index)
```

Here `x` is a real number, and `exp` is the exponential function of AnTT's library of real numbers, the sum of its series, not one that rounds. (The code above leaves out why each divisor isn't 0.) `IsCut scale y entry` says that `entry` is `scale * y` cut toward zero. The one exception is `exp` in Q8.8, whose values from 4.875 on are too large for the format. There the entry is the format's greatest number, 32,767, and the theorem says so.

From this and the contracts above it follows that `Tanh`, `Sigmoid` and `softmax_exp` give the function's value, cut toward zero, at every input from -6 to 5.875 that is a multiple of 1/8, in every format that has a table. For `softmax_exp` that leaves out -6 itself, where it gives 0, and in Q8.8 the inputs from 4.875 on. The softmax never asks for those, since its inputs are at most 0.

The proof never computes with a rounded number. It puts e^(1/8) between two whole numbers over 2⁶⁴, from the first terms of the series and a bound on the rest. Its powers follow, with each product rounded outward. At the 96 inputs all three functions are fractions in such a power, so each entry comes down to comparing whole numbers, which AnTT does for the whole table. The proofs are in [`PowersOfE.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/PowersOfE.antt) and [`Entries.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Entries.antt), and the definitions in [`Functions.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Functions.antt).

Six breaks were refused, one in each table: an entry that is too large or too small by one. The check alone, run on 115 more such entries, refused all of them.

### How close the results are to the real functions

For every input, of the whole range of the format, the result is close to the real function's value:

| | In Q8.8, off by at most | In Q16.16, off by at most |
|---|---|---|
| `Tanh` | 0.01 | 0.002 |
| `Sigmoid` | 0.01 | 0.003 |
| `softmax_exp`, for inputs up to 0 | 0.01 | 0.0025 |

This holds in the wrapping, the saturating and the round-up formats alike. One step of Q8.8 is about 0.004, so 0.01 is two and a half steps. As a theorem:

```
tanh_q8_8_near : (up : Bool) (x : ℤ) → q8_8 (tanh_q8_8 up x) - tanh (q8_8 x) ≤± rat (1 // 100)
```

`q8_8` turns a raw value into the real number that it stands for, `a ≤± b` says that `a` lies between `-b` and `b`, and `tanh_q8_8` is what the contract of `Tanh::activate` says the result is.

These bounds can't be much smaller. Tried on every input, the largest errors are 0.0082 and 0.0015 for `Tanh`, 0.0072 and 0.0028 for `Sigmoid`, and 0.0074 and 0.0025 for `softmax_exp`. In Q16.16 hardly any of it is rounding: tanh bends most between two entries 1/8 apart, while the sigmoid and `exp` are off most past the ends of theirs, at ±6, where the result no longer changes.

The proof bounds how far each function bends away from its tangent within 1/8, which bounds what a straight line between two entries can miss. To that it adds one step for the entries and one for the rounding. It is in [`Bends.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Bends.antt), [`Nearness.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Nearness.antt) and [`CloseTables.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseTables.antt).

Six false theorems were refused: the same six with bounds a little below the largest errors.

### The other tables, and what is computed from them

The other eight tables in the code are checked against the real functions in the same way. In the first four, every entry is the nearest whole number:

| Table | Entry `k` is the nearest whole number to |
|---|---|
| `LOG2_TABLE` of the log-mel spectrogram and the band energies | 2³⁰ log₂(1 + k/32) |
| `LOG2_MANTISSA_Q16` of the uncertainty scores | 65,536 log₂(1 + k/64) |
| `LOG_TABLE` of the micro_speech front end | 65,536 log₂(1 + k/128) − 512 k |
| `SIGMOID_Q16` of the uncertainty scores | 65,536 times the sigmoid of k/4 |

That covers `k` up to 128. `LOG_TABLE` has one more entry, a 0, which is never read.

The int16 tables are TFLite's. Their entries aren't the nearest numbers, but moved a little, so that the line between two of them is off less. So the theorems give a distance:

| Table | Entry `k` is close to | Within |
|---|---|---|
| `SIGMOID_INT16` | 65,536 times the sigmoid of k/24 | 1.2 |
| `EXP` | 32,768 e^(−10 + 5k/256) | 1.47 |
| `RECIPROCAL` and `RECIPROCAL_MICRO` | 32,768 / (1 + k/512) | 1 |

What the code computes from these tables is close to the real functions too, for every input that is named:

| Function | Inputs | Off by at most | Largest error found |
|---|---|---|---|
| `log2_q30`, of the log-mel spectrogram and the band energies | every 64-bit number above 0 | 0.00018 | 0.000171 |
| `log2_q16`, of the uncertainty scores | every 64-bit number above 0 | 4/65,536 | 3.51/65,536 |
| `sigmoid_q16`, of the uncertainty scores | every one | 0.001 | 0.00075 |
| The front end's log2 | every 32-bit number above 0 | 0.0036 | 0.0034 |
| The int16 sigmoid | every one, in units of 1/12,288 | 2/32,768 | 1.05/32,768 |
| The int16 tanh | every one, in units of 1/12,288 | 3.5/32,768 | 1.48/32,768 |
| The int16 softmax's `exp` | −10 to 0 | 4/32,768 | 1.91/32,768 |
| Its 1 / (1 + x), with either table | 0 to 1 | 2/32,768 | 1.45/32,768 |

As two theorems, where `binary_log` is the base-2 logarithm:

```
score_log2_near : (x : ℕ) (h : 𝟘 < whole x) → 0 < x → whole (score_log2 x) * rat (1 // 65536) - binary_log (whole x) h ≤± rat (4 // 65536)
sigmoid_16_near : (x : ℤ) → value (sigmoid_16 int16x8-sigmoid_table-SIGMOID_INT16 x) * rat (1 // 32768) - sigmoid (value x * rat (1 // 12288)) ≤± rat (2 // 32768)
```

The largest errors come from trying many inputs, or all of them where there are at most 65,536, and aren't proved.

The front end's logarithm is much less exact than the others, though its table is the finest. As in TensorFlow Lite Micro, whose results it reproduces, the code divides the way from one entry to the next by 65,536 where 512 would interpolate. Next to nothing is left of it, so the function hardly interpolates at all.

One wrong comment turned up. The documentation of `log2_q16` said that its error is below 4 in units of 1/65,536, which is now proved, and that it reaches 3.09, which is too little: for 1,089,415 it is 3.49. The C++ said below 3. Both now say below 4 ([tinymind #470](https://github.com/danmcleran/tinymind/issues/470)). The code was right in both.

The proof of the logarithm's entries puts e^x between two whole numbers over 2⁶⁴ for any x from 0 to 1, from the first 20 terms of the series, and compares m/32 with 2 to the power of an entry plus and less a half. The proofs are in [`Logs.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Logs.antt), [`LogBends.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/LogBends.antt), [`CloseLogs.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseLogs.antt), [`Quarters.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Quarters.antt), [`CloseScores.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseScores.antt), [`Sixteens.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Sixteens.antt) and [`CloseSixteens.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseSixteens.antt).

Eight breaks were refused, one in each table: an entry that is off by one more, or by three in the int16 tables. So were eight false theorems, with bounds just below the largest errors.

### Relu

`Relu` works for every number type, and compares its input with zero. Rust lets a type define that comparison as it likes, so Rattle assumes nothing about it in generic code, and for a while the theorems above had to assume that `Relu` gives the same result for the same input.

Now the comparison is a method of its own in this repository's copy, `Scalar::at_most_zero`, and each Q format says what it answers: whether the raw value is at most 0. From that, `Relu` is proved to give `max(0, x)` on the raw value, in Q formats of 16 and 32 bits, plain, rounding up or saturating, with any number of fractional bits. The theorems are in [`Instances.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Instances.antt).

For `f32` and `f64`, `at_most_zero` is IEEE 754's `x <= 0`. So `Relu` gives 0 for -0.0 and for anything below, and hands a NaN on.

Six breaks were refused, among them the two branches swapped, 1 in place of 0, and a comparison with 1.

### The softmax's exp

The classification head's softmax takes `exp` of each logit less the largest one, so of values that are at most 0. In Q16.16 and Q8.8, `softmax_exp` reads a third pair of tables through the same `lookup`, except that from -6 down the result is 0. Its contract gives the exact result for every input. In [`Tables.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Tables.antt) it follows that a larger input never gives a smaller result, that the result at 0 is exactly 1, and that for inputs of at most 0 it is from 0 to 1.

That condition matters, and until 0.4.12 the caller didn't always meet it, as the next section says.

Four breaks were refused: a cutoff at -5, one that leaves out -6 itself, 1 below the cutoff, and the two branches swapped.

### The softmax of the classification head

`SoftmaxCrossEntropyLoss::probabilities` turns a head's logits into probabilities. It finds the largest logit, takes `exp` of how far each one is behind it, and divides each result by the sum of them all. The contract says those steps in order. For Q8.8 and Q16.16 it follows that the result is exactly this, in whole numbers that never wrap:

```
softmax_of exp one logits = map (λ share. quotient (share *ℤ one) (sum_of (shares_of exp logits))) (shares_of exp logits)
```

`shares_of` gives `exp (z - largest)` for each logit `z`, `one` is the raw value of 1, and `quotient` rounds toward zero. This holds for any logits that the format can hold, for up to 127 classes in Q8.8 and 32,767 in Q16.16. These are the limits up to which tinymind-rs lets it compile. [`Softmax.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Softmax.antt) proves that the probabilities then have the properties that one expects:

- Each is from 0 to 1.
- A class whose logit is no less than another's never gets a smaller probability.
- Together they are at most 1, and less than one step per class short of it. A step is the format's smallest: 1/256 in Q8.8.

`output_deltas`, which training uses, is proved to give each target less its class's probability. For targets from 0 to 1 that difference is exact. The deltas of the other loss, `SquaredErrorLoss`, are proved to be each target less its logit, limited to the format. Up to tinymind-rs 0.4.12 that difference wrapped, and one too large for the format trained the head away from its target.

**Two bugs were found on the way.** Both are fixed in tinymind-rs 0.4.12, and in tinymind (C++) 28.4.

- **Logits very far apart.** The difference to the largest logit is taken in the format itself. If two logits were further apart than half the format's range, 128 in Q8.8, it wrapped to a value above 0, and `exp` of that is large. For the logits 70 and -70, the probabilities came out as -0.008 and -1.004, where they should be 1 and 0. The predicted class was right, since `predict` compares the logits. Training was wrong, since it uses the probabilities. A difference above 0 now gives the probability 0. The contract of `softmax_exp` turned this up.
- **Too many classes.** The sum is taken in the format too, and each class adds up to 1. With 128 classes or more in Q8.8, it could wrap: 128 equal logits got -1/128 each. This came up in reading the first fix, before the proof. More classes than the format can add up no longer compile.

Twenty breaks were refused, among them the first of these bugs put back, a wrapped difference that gives 1 in place of 0, the difference taken the other way round, the smallest logit in place of the largest, a sum of the logits, shares that aren't divided, and a delta with its sign reversed.

The table's entries [are the values of `exp`](#the-entries-are-the-values-of-the-functions), and what `softmax_exp` gives is [within 0.01 or 0.0025 of it](#how-close-the-results-are-to-the-real-functions). How close the probabilities are to the true softmax is in [the next section](#how-close-the-probabilities-are-to-the-true-softmax). Rattle's copy checks the number of classes when it runs, and rustc when it compiles. For `f32` and `f64`, `softmax_exp` is proved to give the [`exp`](#from-real-scales-to-integer-settings) of Rattle's library. The rest of the head is in the next section.

### How close the probabilities are to the true softmax

The true softmax of a logit is e to its power over the sum of that for all logits. In both formats, each probability is close to it, for any logits and any number of classes `n` that compiles, where `y` is the true probability:

| | Off by at most |
|---|---|
| Q8.8 | 0.01 (1 + n y) + 1/256 |
| Q16.16 | 0.0025 (1 + n y) + 1/65,536 |

```
head_q16_16_near : (logits : List ℤ) (i : ℕ) (z p : ℤ) → At logits i z → At (softmax_of exp_q16_16 (pos 65536) logits) i p
    → (y : ℝ) → y * odds (rat (1 // 65536)) logits ≡ exp (q16_16 z) → q16_16 p - y ≤± rat (25 // 10000) * (𝟙 + whole (length logits) * y) + rat (1 // 65536)
```

`odds` is the sum of e to the power of each logit. The bound grows with the number of classes, and the error does too, because `softmax_exp` gives 0 from -6 down, where the true value is up to 0.0025. If 99 of 100 classes are each about 6 behind the largest, they get 0 where together they should get about a fifth. The largest errors found in Q16.16:

| Classes | Largest error found | Bound there |
|---|---|---|
| 2 | 0.0025 | 0.0075 |
| 10 | 0.022 | 0.027 |
| 30 | 0.067 | 0.073 |
| 100 | 0.197 | 0.204 |

In Q8.8 they are 0.010, 0.037, 0.106 and 0.287, for bounds of 0.016, 0.107, 0.282 and 0.727. These come from rows whose other classes are all equally far behind the largest one, at every distance up to 8, and aren't proved. The predicted class isn't affected, since it is taken from the logits.

A false theorem was refused, with a bound that doesn't grow with the number of classes. The proofs are in [`Fractions.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Fractions.antt) and [`CloseHeads.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/CloseHeads.antt).

### The dense head

`DenseHead` is the classifier that these probabilities train. All of its arithmetic now has contracts, for any number of inputs and outputs and for every number type:

- **`feed_forward`** gives, for each output, the bias plus each of its weights times the input, added in order in 64 bits, and limited to the format at the end.
- **`predict`** gives the place of the first largest of those sums, before they are limited. So it tells two logits apart that are both beyond the format's largest value.
- **`backward`** gives, for each input, the sum over the outputs of the weight times the output's delta, limited once in the same way.
- **`update`** moves every weight by the learning rate times the product of its output's delta and its input, and every bias by the learning rate times the delta. The product with the learning rate is rounded to nearest, and each result is limited to the format.
- **`train`** does all of it on one sample. The prediction, the deltas and what goes back to the input are those of the head as it was before the update.
- **`train_class`** does the same with 1 as the target of the class and 0 for the others. A format that has no 1, such as Q1.15, takes its largest value instead. For a class that doesn't exist, all are 0.

In the Q formats, those that saturate included, more follows. The 64-bit sum is held at the ends of its range too, but for a head of any likely size it never gets there. So each logit is the exact sum of the rounded products, limited once:

```
logits_of fit times (row ∷ weights) (b ∷ biases) inputs = fit (b +ℤ dot_of times row inputs) ∷ logits_of fit times weights biases inputs
```

So a sum that leaves the format on the way and comes back still gives the exact logit. `predict` gives the place of the first largest of exactly these sums, and there nothing is limited at all. This holds for up to 131,071 inputs in Q16.16 and 2⁴¹ - 1 in Q8.8. For other formats the theorems state the limit, which gets smaller with fewer fractional bits. They are in [`Unlimited.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Unlimited.antt), and [`Instances.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Instances.antt) has them for all eight kinds of Q format, 16 or 32 bits, rounding down or up, wrapping or saturating.

Up to tinymind-rs 0.4.12, all of this was computed in the format itself. A logit of 200 became -56 in Q8.8, and another class won. The contracts of that version said so: they gave the exact sum, wrapped.

Twenty-one breaks were refused, among them a bias left out of its sum, a sum that isn't written back, a step that forgets the learning rate or rounds down, an update of the weights only, one that runs twice, a prediction or a returned delta computed after the update, and the target 1 for the next class.

Not proved: that training makes the head any better, or that nothing wraps while it trains. `load_weights` and `clear` are proved to set the weights, and `initialize_weights` [to draw them](#drawing-the-weights). For `f32` and `f64` the contracts say in which order things are added and multiplied. What zero, one, the comparisons, `div_int` and the products of a training step give is [proved for those two](#the-same-for-floats), but the contracts for their `+` and `*` in a network are open.

### The largest value and clipping

`argmax` picks the class in every network and in the head, and `clip_gradient` cuts off a gradient that is too large. Both compare values, so like `Relu` they needed a comparison that Rattle knows something about: `Scalar::above` in this repository's copy.

In all eight kinds of Q format, 16 or 32 bits, rounding down or up, wrapping or saturating, it follows that:

- `argmax` gives the place of a value that no other exceeds, and every value before it is less. So the first one wins a tie. For an empty list it gives 0.
- `clip_gradient` gives the upper bound for a gradient above it, the lower bound for one below that, and otherwise the gradient itself. With the bounds in order, the result lies between them.

The theorems are in [`Winners.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Winners.antt). Ten breaks were refused, among them the least value in place of the largest, a search that starts one place late, one that compares only with the first value, the two bounds swapped, and a comparison that counts equal values as larger.

One change was accepted, and rightly: an `argmax` that also compares the first value with itself gives the same results.

### The predicted class

`predicted_class` picks a class with a feed-forward, an Elman, an LSTM or a GRU network, or with a stack of one to eight layers. It is proved to give what `argmax` picks from the output layer's sums, before the activation. That matters in fixed point: the table of the sigmoid is flat beyond ±6, so two confident outputs can be equal where their sums are not. `output_pre_activations`, which gives the sums, is proved for all of these networks too. The definition is the one that `feed_forward` meets.

Seven breaks were refused, among them picking from the activations instead, in each of the networks.

### The prototype head

`PrototypeHead` classifies without gradients. It keeps the mean of the inputs that it was shown for each class, its prototype, and picks the class whose prototype is nearest.

- **`predict`** passes over the classes that it was never shown, and gives the one with the smallest distance, the first one on a tie. If it was shown nothing, it gives the number of classes.
- **`distance`** gives the distance to one class's prototype, or `None` if there is no such class.
- **`learn`** raises the count of one class by one, unless it has reached the cap. It then moves each value of its prototype by the difference from the input, divided by the count. Nothing else changes, and for a class that doesn't exist nothing changes at all.
- **`set_maximum_count`** sets the cap, at least 1, and lowers the counts above it.
- **`set_prototype`** stores one class's prototype and count, with the count lowered to the cap. **`forget`** sets both to 0 for one class, and **`clear`** for all, as **`new`** does. For a class that doesn't exist, the first two change nothing. `prototype`, `count` and `maximum_count` read what is stored.

The two distances, the sum of the squared differences and the sum of their magnitudes, are proved to be that. In the Q formats, those that saturate included, the terms are added in 64 bits and the sum stops at the largest such number. `predict` gives the first class with the smallest of these sums, and `distance` gives the sum limited to the format.

There, `learn` also moves a prototype the right way: each new value lies between the old one and the input's, for any two values of the format.

Up to tinymind-rs 0.4.12, both had a gap. A distance was added up in the format itself, where it could wrap and make a far prototype look near. And if the difference between a prototype and an input didn't fit the format, the prototype could move away from the input. This page listed the first as not proved, and the second as a condition of the theorem.

The theorems are in [`Choices.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Choices.antt) and `Unlimited.antt`, and [`Instances.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Instances.antt) has them for the same eight kinds of format. Seventeen breaks were refused, among them the farthest class, the last one on a tie, a distance that isn't kept, a class that was never shown, a move by the whole difference or the wrong way, a count that passes the cap, and a cap of 0.

One change was accepted, and rightly: lowering a count that already equals the cap changes nothing. Three more breaks were refused in `clear` and `forget`, such as a count that is kept.

Not proved: that a prototype is the exact mean, and it isn't one, since each step rounds. A distance beyond 64 bits counts as the largest, so two prototypes that far away tie, and the first one wins.

### One step of gradient descent

`update_connection` changes one weight of a network. It is proved to do what its documentation says: cut the gradient off at the bounds, if there are any, then add up the learning rate times the gradient, the momentum times the last change and the acceleration times the one before. The first product is rounded to nearest and the other two toward zero. The weight moves by that sum, which is kept as the last change.

In the Q formats that wrap, the new weight is the exact sum, wrapped once at the end:

```
raw new.weight ≡ wrapped 32 (raw old.weight + nearest frac (rate * gradient) + toward_zero frac (momentum * last) + toward_zero frac (acceleration * before))
```

The names here are short for the raw values. Eight breaks were refused, among them a rate that rounds down, a momentum that rounds to nearest, the acceleration applied to the last change, bounds that are ignored, a step the wrong way, and the two kept changes stored in the wrong order.

This is one step of one connection, for plain gradient descent. The next sections have the networks around it and the other optimizers.

### Training the feed-forward network

`MultilayerPerceptron::train` takes one step of training towards the targets, after a forward pass. Its contract says what every neuron and every connection becomes, for any number of inputs, hidden neurons and outputs, and for any number type, activations and optimizer:

- **An output neuron's delta** is its target less its output, limited to the format, times the slope of its activation.
- **A hidden neuron's delta** is the sum, over the outputs, of its weight to each times that output's delta, times the slope. The weights are those from before the step.
- **A connection's gradient** is the output that it carries times the delta of the neuron that it leads to. A bias neuron's connections follow the same rule.
- **Then each connection is updated exactly once.** Its gradient is cut off at the bounds, if there are any. Its weight loses the learning rate times lambda times itself, if the optimizer has weight decay, but not if it is a bias weight. Then the optimizer takes its step.
- **The learning rate** changes last, as the optimizer's schedule says, so the step uses the old one. The other settings and the outputs stay as they were.

The slopes are proved as well, in terms of the output `y` as the code computes them: `1 - y * y` for `Tanh` and `y * (1 - y)` for `Sigmoid`, each operation rounded and fitted to the format, 1 for `Linear`, and for `Relu` 1 if `y` is positive and otherwise 0.

The code doesn't work connection by connection. It clips every gradient first, then decays every weight, then goes through the updates output by output, one column of the weights at a time. A comment there says that this gives the same result as doing all three for each weight. The proof shows that it does. It is in [`Training.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Training.antt), and the definitions, from `OutputDelta` to `Trained`, are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt).

Twenty-eight breaks were refused, among them a slope that is left out or taken from the other layer, a gradient added to the old one, an input that is missed, bias weights that decay, a weight that is updated twice, two rates swapped, gradients computed before the deltas, and a schedule that moves the rate before the update.

A new network starts with the settings that the documentation says. For this network, the stacks and the recurrent ones, the learning rate is 2⁻², the momentum 2⁻¹ and the acceleration 2⁻⁴, there are no bounds for gradients, and the optimizer is the one that was given. In a Q format, `pow2_neg` is proved to give exactly that power of two, or 0 if it is below the format's resolution. In a format that has no 1, such as Q1.15, 2⁰ is the largest value. The inputs that a new stack remembers are zero. Its weights are [drawn in order](#drawing-the-weights). Eight breaks were refused, among them a rate of 2⁻¹, bounds that are set from the start, and a power that is one place off. So was a false contract, that a power below the resolution is one raw unit.

`calculate_error` is proved too, for this network, the stacks and the recurrent ones. In a Q format it gives:

```
mean_square up bits frac raw one other =
    pos (min (held_total (λ it. gap_squared up bits frac (raw it.0) (raw it.1)) (side_by_side one other) / length one) (2 ^ (bits - 1) - 1))
```

That is the mean of the squared differences between the targets and the outputs, rounded down, or the format's greatest value if the mean is above that. Each square is without its extra fractional bits, and the sum stops at the greatest `u64`. Up to tinymind-rs 0.4.12 the sum was in the format itself and wrapped: in Q8.8, a target of 16 and an output of 0 gave an error of 0. For `f32` and `f64` the contract says nothing.

Not proved: that these deltas are the derivatives of the loss, which is calculus on real numbers and outside of what fixed point can say, that training makes a network any better, or that nothing wraps on the way. The methods that set weights are [proved too](#setting-the-weights), and so are [those that draw them](#drawing-the-weights). The [stacks of layers](#training-the-stacks-of-layers) and the [recurrent networks](#training-the-recurrent-networks) are in sections of their own.

### Training the stacks of layers

`NeuralNetwork` in `network.rs` is the network of any depth: a stack of one to eight `Dense` layers, each of any size and with an activation of its own. Its `feed_forward`, `output_pre_activations` and `train`, and the `feed_forward` of `InferenceNetwork`, have contracts for all eight depths, for any number type and, in training, any optimizer.

- **The forward pass** runs the layers in order. Each neuron's output is the activation of the bias weight plus the weighted sum of the outputs of the layer before, which for the first layer are the inputs. No weight changes.
- **The last layer's deltas** are those of [the feed-forward network](#training-the-feed-forward-network): the target less the output, times the slope.
- **Every other layer's deltas** come from the layer after it: the sum of the neuron's weights to that layer, each times the delta there, times the slope. The weights are those from before the step.
- **Then each connection is updated exactly once**, as in [the recurrent networks](#training-the-recurrent-networks). Its gradient is the output that it carries, from the forward pass, times the delta of the neuron that it leads to. Its weight decays, if the optimizer has weight decay, but not if it is a bias weight. Then the optimizer takes its step, one and the same step for all the layers.
- **The learning rate** changes last, and everything else stays as it was.

For two layers, the part of the contract about the step reads as follows, with the operations of the number type left out:

```
LayerTrains … (OutputDeltaIs … targets) net.0.outputs net.1 net'.1
    × LayerTrains … (HiddenDeltaIs … net.1 net'.1) inputs net.0 net'.0
```

`net` is the network before the step and `net'` after it. The first line is the last layer, which learns from the targets. The second is the first layer, which learns from the old weights and the new deltas of the last.

A macro writes the code for each depth, and the proofs for each depth are made from the same lemmas. They are in [`Layers.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Layers.antt), and the definitions, from `LayerRuns` to `LayerTrains`, are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt).

`to_inference` is proved to copy every weight to its place, and the copy's forward pass follows the same definition as the network's.

Thirty-seven breaks were refused, and so were five false contracts. Among the breaks are a slope left out, a sum sent back that starts at one, a layer fed the wrong outputs, gradients taken after the update, an optimizer step begun twice or too late, hidden layers that don't decay or are updated twice, and two rates swapped.

Not proved: what is left open [for the feed-forward network](#training-the-feed-forward-network) is open here too. `set_weights` is [proved](#setting-the-weights), and so is [which weights a new stack draws](#drawing-the-weights).

### Setting the weights

A network's weights can come from elsewhere, such as a training run on a computer. The methods that set them have contracts in all the networks: `MultilayerPerceptron`, `NeuralNetwork`, `ElmanNetwork`, `LstmNetwork`, `GruNetwork` and the dense head. In a `MultilayerPerceptron` they belong to its two layers. Each puts every weight in its own place and changes nothing else: not the gradients, the earlier steps, or the outputs. The methods that read weights give them as they are.

Four breaks were refused: biases that are left out, in two places, and weights that are stored as the last step or as the gradient.

### Drawing the weights

A new network draws its weights from a function that the caller gives, such as [glibc's `rand`](#glibcs-rand) scaled to a range. Which weight gets which number matters: a run repeats one of tinymind (C++) only if the numbers go to the same places. So the contracts say it for every network, and for any function:

```
Drawn Post function [] last = last ≡ function
Drawn Post function (x ∷ items) last = (next : F) × Post function tt x next × Drawn Post next items last
```

`Post` is what the caller's function is known to do in one call: from the state `function` it gives `x` and is left in the state `next`. So `Drawn` says that the weights, read in the stated order, are the results of calls that follow each other, with none left out and none in between. The orders are:

- **`ElmanNetwork`**: the input neurons, their bias neuron, the hidden neurons, their bias neuron, the output neurons, and the recurrent neurons. Each neuron draws its connections in order.
- **`LstmNetwork` and `GruNetwork`**: the same as `ElmanNetwork`. A neuron that leads to the cells draws cell by cell, and for each cell gate by gate.
- **`NeuralNetwork`**: layer by layer, each input's row of weights and then the bias row. Then come as many calls as the last layer has outputs, whose results are thrown away, as in tinymind (C++), where output neurons have weights that nothing uses. The contract says that too, for all eight depths. A `MultilayerPerceptron` is the one with two layers.
- **The dense head**: output by output. Its biases are zero.

The invariants of most loops look back from the end: if what is left is drawn from here on, then everything is drawn from the start. For the stacks it is the other way round: the rows so far are drawn, and the rest are to come. The invariants and their lemmas are in [`Invariants.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Invariants.antt) and [`Drawing.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Drawing.antt).

Sixteen breaks were refused, among them weights that are set back to zero, a number that is drawn and thrown away, a bias neuron that draws too early or twice, a stack that lends the same row each time, a layer that starts one row late, and one unused draw too few. So were four false contracts: a bias row that comes first, output neurons before the hidden bias, a hidden bias that is left out, and one unused draw more. Two more breaks were refused only because they changed the names that the proof uses, which shows nothing.

Not proved: that the order is the one of tinymind (C++). The definition above comes from the code and its comments, and tests compare whole runs. Nor is anything said of whether the numbers are good ones to start from. That depends on the caller's function. Drawing never panics, if the caller's function doesn't. A break showed that this has to be said: a stack that leaves a layer one row too early was accepted at first, since it then subtracts too much and stops, and gives no wrong weights. Now it is refused.

### The adaptive optimizers

The contract of `train` leaves open what the optimizer's step is. Each fixed-point optimizer fills that in with its own:

- **`Sgd`** takes [the step above](#one-step-of-gradient-descent).
- **`Adam`** updates the running means of the gradient and of its square, divides each by 1 less the power of its beta if that is above 0, and moves the weight by the rate times the first over the root of the second plus epsilon. Before the first update of a step, each power is multiplied by its beta once more.
- **`RmsProp`** does the same with the gradient itself over the root of the mean square, without the correction. The default settings for both, in Q16.16 and Q8.8, are proved to be the documented ones. Since 0.9.0 `RmsProp` has the epsilon of `Adam`.
- **`new`**, for each of these, refuses [a setting out of range](#settings-that-are-checked).
- **`WeightDecay`** and **`Scheduled`** take the step of the optimizer that they wrap. The first adds its lambda. The second multiplies the rate by a factor each time that an interval of steps is complete.

Every operation is the number type's own, and the definitions, such as `AdamSteps` in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt), fix their order. The square root is [the exact one, rounded down](#the-fixed-point-square-root).

Thirteen breaks were refused, among them a missing correction, one with the other beta's power, a mean that isn't kept, epsilon added under the root, the square multiplied first, which rounds differently, powers that are swapped, and clipping that is ignored.

Not proved: that no step divides by 0 or overflows. `new` takes only an epsilon above 0, and then the sum with the root is above 0, unless it wraps. The versions for floats are in the next section.

#### The same for floats

`AdamFloat` and `RmsPropFloat` train networks of `f32` or `f64`. Their settings are `f64` for both, as in tinymind (C++), and are rounded to the network's format where they meet its numbers. The contracts say which operations give each result and in which order, each rounded as IEEE 754 says:

```
mean        = beta * mean + (1 - beta) * gradient
square      = beta * square + (1 - beta) * gradient * gradient
corrected x = x / (1 - power), or x before the first step
step        = rate * mean / (sqrt square + epsilon)
```

- **Each `1 - beta` and `1 - power`** is taken in `f64`, and only then rounded to the network's format. So is the square root.
- **`begin_step`** counts the step and multiplies each power by its beta once more, in `f64`. The count wraps at the size of a `usize`, and after a wrap to 0 one step goes without the correction.
- **`update_weight`** clips the gradient first, adds the step to the weight, and changes nothing else but the two means.
- **`new` and `default`** give the settings that the documentation says, down to the last bit of 0.9, 0.999 and 1e-8, and powers of one.

The number type itself has contracts for floats now as well: zero, one, the comparisons, `div_int`, and the products of a step of gradient descent. **`pow2_neg`** stops after 1,100 halvings. It is proved to give what `n` of them would for any `n`, since both formats are at 0 by then.

As in [the conversions](#the-same-through-floating-point), results are compared up to a NaN's bits. The definitions, such as `AdamFloatSteps`, are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt), and the lemmas, which hold for both formats at once, in [`Stepping.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Stepping.antt).

Twenty-one breaks were refused, among them the other beta, the square times the mean instead of the gradient, the two means in each other's place, the root of the uncorrected mean, two steps counted at once, powers that start at 0, a halving that quarters, 100 halvings too few, and a default epsilon ten times too large. Seven more were refused only because they changed the names that the proof uses, which shows nothing.

Not proved: how far rounding takes the result from the exact one, or that no step gives an infinity or a NaN. With an epsilon of 0 and a gradient that was always 0, it is 0 over 0.

### Settings that are checked

Since 0.10.0, the setters of the networks and the optimizers check what they are given, as those of Q-learning did before. A setting that is refused gives an error that names it, and the network stays as it was. Both are proved, and so is which settings pass:

| Setting | Passes if it is |
|---|---|
| Learning rate | At least 0 and not infinite |
| Momentum and acceleration rates, `WeightDecay`'s lambda, `StepDecay`'s factor | From 0 to 1 |
| `Adam`'s betas, `RmsProp`'s decay | From 0 up to, but not including, 1 |
| Epsilon | Above 0 and not infinite |
| Gradient clip | None, or a range whose lower end isn't above its upper end |

No NaN passes any of these. The contracts say this in the comparisons and the subtraction of the number type: a number is taken for infinite if it less itself isn't 0. For the epsilon of `AdamFloat` and `RmsPropFloat`, which is an `f64`, it is also proved what that comes to: the epsilon passes exactly if it is above 0 and finite once it is rounded to an `f32`. So 1e-50 is refused, since an `f32` network would add 0. The proof is in [`Settings.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Settings.antt). If more than one setting of an optimizer is out of range, the error names the first one.

### The best action

`best_action` picks what Q-learning does in a state. It gives the first action with the largest Q value. If all of them tie, it gives none, and its caller takes a random one. An only action is given without a look at its value.

The theorem holds in all eight kinds of Q format, for any number of actions. It asks that each action has one Q value, as the contract of `QTable` says for a state and actions that are in the table. `QNetwork` [promises less](#q-values-from-a-network), so there the contract says only how the values that were read are compared.

Nine breaks were refused, among them the least value, the last one on a tie, a tie that is never seen or seen where a value is lower, and a largest value that isn't kept.

### The update of a Q value

`update_from_experience` learns from one step: a state, an action, a reward and the new state. If the learning rate is above 0 and the table has the state and the action, the new Q value of that action is

```
(1 - rate) * old + rate * (reward + discount * future)
```

with each operation the number type's own, in this order. `future` is the Q value, in the new state, of the action that `best_action` picks, or of the first valid one if all tie. If no action is valid, or the new state isn't one of the environment's, it is 0. Otherwise no Q value changes. The new state is stored either way, or none if the environment doesn't have it, and the settings stay as they were. With a `QTable`, no other value in the table changes.

Seven breaks were refused, among them an old value that isn't faded, the best value of the old state, a discount that is left out, a value stored for the wrong state, one state too many, and action 0 in place of the first valid one.

Which actions are valid is up to the environment, so the contract only says that the list it gave is the one that was used.

`take_action` returns only an action from the list that the environment gave, whether it was picked at random or as the best one. With a percentage of 0 it never explores, so an action is random only if all the best ones tie. A percentage above 100 is refused. Two breaks were refused, a percentage of 101 and a random action that is its place in the list.

The setters of the rate and the discount store a value from 0 to 1. For any other, a NaN included, they give an error that names the setting, and change nothing. A new learner is made only if all three of its settings are in range. Five breaks were refused, among them a check that looks at the old rate, and a rate and a discount that are swapped.

A format without integer bits, such as Q1.15, has no 1 to compare with, and is refused. Up to 0.6.3 its 1 wrapped to -1, so every rate was refused there and the learner never learned ([#455](https://github.com/danmcleran/tinymind/issues/455)).

Not proved: how often each action is picked at random, that the values converge, or what a `QNetwork` learns.

### Q values from a network

`QNetwork` keeps no table. It asks one network for the Q values, trains it when a value is stored, and has a second one, the target, for looking ahead. Three things are proved:

- **`q_value`** gives the online network's output for the action, by the same definition as [the network's own](#the-trainable-network-and-its-inference-copy), or 0 for an action that it doesn't have.
- **`future_q_value`** gives the same of the target network, and changes nothing.
- **`set_q_value`** either leaves all weights, the count and the target alone, or counts one training step more. When the count reaches the interval, it goes back to 0 and the target gets exactly the online network's new weights. Until then the target stays as it is. An action out of range never trains.

The function that turns a state into inputs is a pointer in a field, and Rattle can't state what such a function gives. So the contracts say that there are inputs for which the network gives this value, but not that they are the ones for this state.

Eight breaks of these and of `initialize` were refused. Six of them for a reason that counts, among them a value read for the wrong action, a target that is refreshed one step late or never, and a count that doesn't go back to 0. The other two read from the wrong network. They were refused only because they changed the names that the proof uses, which shows nothing.

## The recurrent network and its inference copy

An Elman network remembers: its hidden layer also reads its own outputs from the step before. There is one that trains, `ElmanNetwork`, and an `InferenceElman` that `to_inference` makes from it, which keeps only the weights and leaves the hidden outputs to its caller, in `state`. Both have contracts, for any number of inputs, hidden neurons and outputs, and for any number type and activations.

One definition, `ElmanGives` in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt), says what a step gives. A hidden neuron's sum is its bias's weight times one, plus the sum over the inputs, plus the sum over the previous step's hidden outputs, in that order, and each of the two sums starts from zero. Its output is the activation of that. The output layer is as in the [network above](#the-trainable-network-and-its-inference-copy).

- `InferenceElman::feed_forward` returns those outputs, and leaves the new hidden outputs in `state`.
- `ElmanNetwork::feed_forward` stores both, and leaves every weight as it was. `learned_values` and `hidden_outputs` read them.
- `to_inference` copies exactly the weights. A new network and one after `reset_state` have hidden outputs of zero, which is where a sequence starts, and a new one has bias outputs of one.

**They agree.** The theorem `same_elman`, in [`Recurrent.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Recurrent.antt), is about whole sequences: two runs with the same weights that both start from zeros, and whose steps meet the definition, have the same outputs at every step, however long the sequence is. As above, it asks that the same operands always give the same result. The Q formats' operations are proved to do so, and so are `Linear`, `Relu`, `Tanh` and `Sigmoid` in those formats, so there nothing is assumed (`same_fixed_elman`). For `f32` and `f64` it is assumed throughout.

Since 0.9.0 `ElmanNetwork` is one kind of [`RecurrentNetwork`](#networks-with-gates-lstm-and-gru), whose contract speaks of cells with any number of gates. An Elman network's cells have one. The theorems `elman_gives` and `elman_runs`, in [`Gates.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Gates.antt), say that a step and a sequence of steps by that contract are ones by `ElmanGives`. That joins the two contracts, so `same_elman` holds for the network and its copy.

The code goes through its lists with nested loops that write through borrowed slices, up to four lists side by side. The invariants say what must hold of the entries that are left for the whole list to come out right, so nothing has to be said about positions until the end.

Nineteen breaks were refused, among them the previous step left out, or added before the inputs, which can give another result where sums saturate or are floats, hidden outputs that are not passed on to the next step, inputs that are never loaded, a sum that forgets what came before, the hidden layer's activation in the output layer, a gradient read for a weight, a step that changes a weight, and a reset that keeps the hidden outputs.

[Setting the weights](#setting-the-weights), [`predicted_class`](#the-predicted-class) and [`train`](#training-the-recurrent-networks) are proved in sections of their own.

## Networks with gates: LSTM and GRU

`LstmNetwork` and `GruNetwork` are recurrent networks whose hidden cells decide with gates what to keep and what to replace. Since 0.9.0 they and `ElmanNetwork` are names for one type, `RecurrentNetwork`, with the kind of cell as a parameter. One contract and one proof cover all three, and each kind says what a step of its cell does. tinymind-rs has no inference copy of them to compare with. So the proof compares each step with a written definition, `RecurrentGives` with the steps of the two kinds of cell, in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt), for any number of inputs, cells and outputs, and for any number type.

Every gate has a sum: its bias's weight times one, plus the sum over the inputs, plus the sum over the cells' outputs of the previous step, in that order, and each of the two sums starts from zero. Then, for each cell of an LSTM:

```
candidate = hidden activation of gate 0's sum
input, forget, output = sigmoid of the sums of gates 1, 2 and 3
state = forget * state before + candidate * input
out = tanh(state) * output
```

And for each cell of a GRU, whose third gate has its past sum scaled before it is added:

```
update, reset = sigmoid of the sums of gates 0 and 1
candidate = tanh(bias and inputs of gate 2 + reset * past of gate 2)
out = out before + update * (candidate - out before)
```

The operations are the number type's own, with their rounding, and the definition fixes their order. The output layer is as in the [network above](#the-trainable-network-and-its-inference-copy).

- `feed_forward` stores exactly that for every cell and every output, and leaves every weight as it was. `learned_values`, `hidden_outputs`, `output_pre_activations`, the LSTM's `cell_states` and the methods that return weights read what they say.
- A new network and one after `reset_state` have outputs of zero, and an LSTM states of zero too. A reset keeps the weights.
- **The definition leaves no choice.** The theorem `same_recurrent`, in [`Gates.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Gates.antt), says that two runs with the same weights, from the same state, whose steps meet the definition, have the same outputs at every step, however long the sequence is. [`Instances.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Instances.antt) applies it to the two networks, with the code's own operations and tables in the six formats that have tables, where nothing is assumed about those.

The step's contract asks that the bias neurons' outputs are one. A new network has that, and a step keeps it.

Twenty-three breaks were refused, among them an input's or the previous step's part left out of a gate's sum, two gates swapped, the candidate through the wrong activation, an output made from the state before the step, a state that isn't stored, the update gate used for the reset gate, a difference taken the other way round, and a reset that keeps the state.

Not proved: that the definition is the right one, beyond reading it against the equations. [Setting the weights](#setting-the-weights) and [`predicted_class`](#the-predicted-class) are proved in sections of their own.

### Training the recurrent networks

`ElmanNetwork`, `LstmNetwork` and `GruNetwork` each have a `train` that takes one step towards the targets, after a forward pass. Its contract follows [the one of the feed-forward network](#training-the-feed-forward-network), for any size, number type, activations and optimizer. An output's delta, a connection's gradient and the change of the learning rate are as they are there. What each weight does with its gradient differs in one way: it isn't cut off beforehand but in the optimizer's step.

An Elman network's hidden deltas are those of a feed-forward network. In the other two, the sum over the outputs reaches a cell's output, and each gate has a delta of its own. For each cell of an LSTM:

```
squashed = tanh(state)
outer = sum * squashed
inner = sum * output gate * slope of tanh at squashed
candidate's delta = inner * input gate * slope at the candidate
input gate's delta = inner * candidate * slope at the input gate
forget gate's delta = inner * state before * slope at the forget gate
output gate's delta = outer * slope at the output gate
```

And for each cell of a GRU:

```
candidate's delta = sum * update gate * slope at the candidate
update gate's delta = sum * (candidate - out before) * slope at the update gate
reset gate's delta = candidate's delta * past of the candidate * slope at the reset gate
```

- **Each gate's connection** gets as its gradient the output that it carries times its gate's delta in its cell. For a GRU's candidate, a connection from the previous step takes that delta times the reset gate.
- **Then each connection is updated exactly once.** Its weight decays, if the optimizer has weight decay, but not if it is a bias weight. Then the optimizer takes its step.
- **Everything else in a cell** stays as it was: its output, its state and its gates.

The definitions, from `LstmDeltas` and `GruDeltas` to `GatedLearned`, are in [`Lib.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/specs/Lib.antt). The proof for the gates is in [`Gated.antt`](https://github.com/danmcleran/tinymind-rattle/blob/main/tinymind/proofs/Gated.antt). The code hands a neuron's weights to the optimizer as one flat list, and the deltas come from an iterator, so it had to be shown that both keep every weight with its own cell and gate.

Forty-six breaks were refused, and so were five false contracts. Among the breaks are two gates' deltas swapped, the forget gate's taken from the new state, a slope left out or taken elsewhere, a reset gate left out of a recurrent weight, the first input missed, an update before the gradients, bias weights that decay, and a layer that is updated twice or never.

Not proved: that these are the derivatives of the loss. They aren't its full ones, because the back-propagation is truncated, as tinymind-rs's documentation says: it goes one step back in time, to the weights that read the previous step's outputs, and no further. As above, it isn't proved that training makes a network any better, or that nothing wraps on the way.

## Layers that copy and pick

Some int8 layers do no arithmetic, or none but a comparison. What can go wrong there is the place that a value is taken from.

| Layer | What is proved, for every size |
|---|---|
| `QEmbedding` | The output for a token that the table has a row for is that row, rescaled if there is a requantizer. For any other token it is filled with the code for 0. `forward` names the first token without a row and its position, if there is one |
| `QSlice` | Row `i` of the output is row `OFFSET + i` of the input |
| `QTranspose` | Each value is the one at the same four indices of the input, once they are put back in the input's order |
| `QResizeNearest2D` | Each pixel is the one at the row and the column that the two index tables name, if the input has it |
| `QReduceMax` | Each value is the greatest of its column |
| `QArgMax` | Each value is the place of the greatest of its column, and the first one on a tie |

`QEmbedding`'s contract asks for as many outputs as tokens. The code for 0 is the requantizer's zero point, or 0 without one. Up to 0.5.0 the output of an unknown token was left as it was, and the contract didn't cover it. The contract of `QResizeNearest2D` doesn't say what happens for an index that isn't there, where the documentation says that the output is left as it was. That the index tables of a resize are the right ones is up to whoever makes them.

`QTranspose` stores both of its arrays flat, so its contract is about places:

```rust
specs.Every (λ place made. specs.At input.now (specs.transposed_from D0 D1 D2 D3 P0 P1 P2 P3 place) made) 0 output.new
```

`transposed_from` splits the output's place into its four indices, multiplies each by the step of the input's dimension that it stands for, and adds them up. The contract covers every size and all 24 orders. The code counts four loops instead and never divides, so the proof has to show that the two agree, that the loops fill the output exactly, and that no step leaves the input. The example in tinymind-rs's documentation is checked against `transposed_from` too, which shows that the definition is the usual transpose there.

Eight breaks were refused in the first version of these layers: a requantizer that is skipped, a token's neighbouring row, half the offset, a neighbouring column, a maximum that starts at 0, one that forgets the old value, a tie that goes to the last place, and a place that is one off.

Ten breaks of the transpose were refused as well: two steps of the input swapped, a last step of 2, two sizes swapped, loops that run over the wrong sizes, two loops that take each other's step, two that take each other's index, a row that starts one too late, one that is read at another step, one that is one value short, and an order that names a dimension twice.

## glibc's rand

tinymind's C++ examples draw their weights with `rand()`, so tinymind-rs has its own copy of glibc's generator, to repeat a C++ run bit for bit. It is proved to give the sequence that glibc's algorithm defines, for all 2³² seeds and however many draws.

The definition is in `tinymind/specs/Lib.antt`. `words seed index` lists the numbers from `index` back to 0, and `following` makes the next one:

```
following index before =
    cond (ltb_ℤ (pos index) (pos 31)) (modulo (pos 16807 *ℤ wrapped 32 (pos (get_or before 0 0))) 2147483647)
        (cond (ltb_ℤ (pos index) (pos 34)) (get_or before 30 0) ((get_or before 2 0 + get_or before 30 0) % 2 ^ 32))
rand seed drawn = word seed (344 + drawn) / 2
```

`ltb_ℤ` is less-than. The code doesn't keep that list. It keeps the last 34 numbers in a ring, and the proof's invariant, `Holds`, says that each is in its place. `new` is proved to set this up, and each draw to return the next number and to keep it so:

```rust
pub fn next_i32(&mut self) -> i32
    ensures {
        (seed drawn : ℕ) → specs.Holds seed (344 + drawn) self.old.ring self.old.pos
            → (result ≡ pos (specs.rand seed drawn)) × specs.Holds seed (345 + drawn) self.new.ring self.new.pos
    }
```

The code never multiplies by 16,807 outright, since the product needs more than 32 bits. It uses Schrage's method, which splits the number by 127,773 first, and `proofs/Random.antt` shows that the result is the same, also for the negative numbers that large seeds start with.

A definition can be wrong as well as code can. So this one was also written out in Python and compared with the real `rand()` of glibc 2.39, over 500 draws from each of 500 seeds. All agreed. That is a test, not a proof.

There is no limit on the number of draws. Up to tinymind-rs 0.6.2 there was: a generator counted its draws in a `usize`, and on a 32-bit machine that was full after about 4.3 billion. Since 0.6.3 it keeps only its place in the ring, so a draw always returns if that place is below 34. `new` sets it so, and each draw keeps it so.

Six breaks were refused: a wrong constant in Schrage's method, a wrong correction of its negative results, a seed of 0 left as it is, 309 numbers thrown away in place of 310, a lag of 4 in place of 3, and a low bit that isn't dropped.

## The move to tinymind-rs 0.5.0

tinymind-rs 0.5.0 replaced many sums that could wrap with sums that stop at the end of their range. The contracts here described the old behavior, so they no longer held and were changed with the code: in the dense, convolution, normalization, addition and attention layers, the decision trees, the FFT, the two heads and training.

For the changed code, 54 breaks were refused, and so were 16 false contracts. Among the breaks are a sum that wraps again, a second pass over large biases that is missing or takes the wrong requantizer, a size check that looks at the wrong size, a tie that goes to the later class, and a 64-bit sum that is one bit off. The false contracts include the old ones, with sums that wrap.

One break was accepted, and rightly: if the check for a large bias takes every negative bias for one, those outputs are computed twice, with the same result.

## The move to tinymind-rs 0.6.0

tinymind-rs 0.6.0 finishes what 0.5.0 began: limits that were only stated in comments are now checked, or gone. Two contracts changed with it, those of [the rescaling](#the-int8-rescaling) and of [`QEmbedding`](#layers-that-copy-and-pick), and `calculate_error` got [one](#training-the-feed-forward-network).

For the changed code, 21 breaks were refused, and so were seven false contracts. Among the breaks are a cut-off that comes one shift early or late, an unknown token that isn't reported or whose row gets the wrong code, a mean that is taken over the wrong number, and a network that compares its outputs with themselves. The false contracts include that of 0.5.0 for the shift. Rattle's answer to it shows a shift of 32 as a case where it fails.

Much of the rest of 0.6.0 is the training of int8 layers on the device, which has [a section of its own](#training-int8-layers), and the builders that turn real numbers into scales (`int8/calibration.rs`). Some of the builders have [contracts](#from-real-scales-to-integer-settings) by now. All are proved memory safe, like the whole crate, and their results are compared with tinymind (C++)'s by the integration tests. The general and the transposed convolution (`int8/conv_general.rs`) got theirs [later](#general-and-transposed-convolution).

## The move to tinymind-rs 0.6.1

tinymind-rs 0.6.1 makes two int8 layers faster on Cortex-M4 and Cortex-M7 processors, and says that the results stay the same. No contract of a layer changed here, so the proofs confirm it, for every input and every setting:

- **[Addition and subtraction](#int8-addition-subtraction-and-multiplication)** round each input once, with `FastAddInput`, where they used tables.
- **[Convolutions](#convolution)** with several input channels add their products in blocks of eight, and in the padding too.

Kani proofs in tinymind-rs check the first of these too. The code for processors without 32-bit atomics keeps the older forms. This crate is built for x86-64, where they run only for unusual settings and short rows, but the same proofs also pass with the two constants set the other way.

## The move to tinymind-rs 0.6.2

The contracts here for 0.6.1 held only under some conditions, and comparing those with tinymind (C++) turned up faults in both libraries. tinymind-rs 0.6.2 fixes them. Every contract that changed here got stronger:

| Function | For 0.6.1 | For 0.6.2 |
|---|---|---|
| [`sigmoid_int16`, `tanh_int16`](#sigmoid-and-tanh-for-int16) | Exact for a multiplier from 1 to 32,767 and a shift from 0 to 30 | Exact for any multiplier. A shift outside 0 to 31 counts as the nearer end |
| [`QLstmSequence`](#int8-layers-over-a-sequence) | The same condition for the hidden state | Exact for any settings |
| [`int8::QSoftmax`](#softmax-for-int8), [`int16x8::QSoftmax`](#softmax-for-int16) | Outputs only for a multiplier that isn't negative | Outputs for any settings |
| [`qvalue_to_affine_int`](#between-int8-and-the-q-formats) | A result past the int8 range is cut to 8 bits | It stops at the end of the range |
| [`QMfcc`](#the-log-mel-spectrogram) | Exact for up to 65,535 bands | Exact for every size that compiles |

Two of those were wrong results in tinymind-rs that the proofs of 0.6.1 had not reported:

- **A sigmoid or tanh with an input scale above about 2.67** needs a multiplier above 32,767, and the code took it for 32,767. The contract promised a result only up to there, so it was true, and said nothing about the rest.
- **A result above 127, with a `qmax` above 127,** came out negative, such as -56 for 200. The contract described that cut as it was, so it was true as well.

A proof shows that the code does what its contract says. Whether the contract asks for enough is for people to judge, and here the conditions were the place to look.

For the changed code, 34 breaks were refused, and so were 12 false contracts. Among the breaks are the old limit on the multiplier, the short way taken for multipliers that are too large for it, a shift that stops at 30, a negative multiplier or a positive `diff_min` that counts after all, and a result that stops at 126. The false contracts include the old ones: the sigmoid with the limit of 0.6.1, and the cut to 8 bits. Two more tries were refused but don't count here: one because a fact that the proof names had gone, the other because its outputs may be the same.

The rest of 0.6.2 is in the builders that turn real numbers into settings (`int8/calibration.rs`, `int16x8/calibration.rs`). All of those have [contracts](#from-real-scales-to-integer-settings) by now.

## The move to tinymind-rs 0.6.3

tinymind-rs 0.6.3 fixes the three bugs that the proofs of 0.6.2 had turned up, and two limits that their conditions showed. Every contract that changed here got stronger. None asks for more than before, with one exception that the crate now checks itself: a frame has at most 2³¹ sampled pixels.

| Function | For 0.6.2 | For 0.6.3 |
|---|---|---|
| [`int16x8::QAdd`](#int16-addition) | The sum of the two inputs wraps to 32 bits | It is held within 32 bits, as in `int8::QAdd` |
| [`ScheduledSampling::select_input`](#the-abstention-gate-and-two-training-helpers) | Exact if 1000 times the number of steps fits in a `usize` | Exact for a schedule of any length |
| [The statistics of `QTtaAdapter` and `QTtaCalibrator`](#test-time-adaptation) | A variance that can be 0 or `i64::MIN` where it shouldn't be | Within two units of the exact variance |
| The two `observe` functions | Nothing about whether they return | They return without a panic, for every size that compiles and fits the address space |
| [The palettized layers](#weights-from-a-palette) | Exact if the place where the last table ends fits a machine word | Exact without that condition |
| [`GlibcRand`](#glibcs-rand) | Right until its count of draws is full | Right for any number of draws |

The first two bugs were found by reading the contracts and not by a refused proof: one contract described the wrong result as it was, and the other had a condition that ruled it out. The third came up while its contract was being written.

For the changed code, 32 breaks were refused, and so were eight false contracts. Among the breaks are a carry lost or a borrow turned around in the long division, a mean or a variance that isn't rounded, a remainder that is dropped, a count of 2⁶⁴s that is off, a frame that never ends, a bit of the share taken from the wrong end, and a table's place that wraps. The false contracts include a variance within one unit, which isn't true, and a convolution whose places never overflow, whatever its size.

Two of the false contracts were accepted at first. The clause that they changed, `total_if`, says that a function ends, and in Rattle an overflow counts as an end. So the contracts here said less than was meant. Each of them now has a clause about panics too, and with it both were refused. The other files had both clauses already.

## The move to tinymind-rs 0.7.0

tinymind-rs 0.7.0 fixes what the proofs of 0.6.3 and the other two projects had turned up. The contract of `build_hann_window` had described the old result for one sample, and says the new one now. Every other contract that changed got stronger.

| Function | For 0.6.3 | For 0.7.0 |
|---|---|---|
| [`round_float_to_int`](#rounding-an-f32-to-the-nearest-whole-number) | One half added and the fraction dropped, which is wrong for some values | The nearest whole number, for every `f32` |
| `one` | 1 in the format, wrapped to -1 where there is no 1 | Exactly 1. A format without one is refused |
| `pow2_neg` | 2⁰ wraps to -1 in a format without a 1 | It is the largest value there |
| [`QTemporalUncertainty::observe`](#uncertainty-over-time) | Stores the class modulo 2¹⁶ | Stores the class. More than 65,536 are refused |
| [`QDetectionPostProcess::forward`](#finding-objects-with-boxes) | Right with at most 2³² class scores in the regular form | Right for every size that it accepts |
| [`build_mel_filterbank`](#from-real-scales-to-integer-settings) | Right for at most 65,535 bins | Right for every size. More bins are refused |
| `build_hann_window` | 0 for a periodic window of one sample | 1.0, stored as 32767, for any window of one sample |

For the changed code, 11 breaks were refused. Three are for the [rounding](#rounding-an-f32-to-the-nearest-whole-number). The others are a size check that lets through twice as many classes, for both kinds of indices, or twice as many scores, a check that lets a format without a 1 pass, the least value in place of the largest for 2⁰, the largest value for every power, a target of one half for the class, and a class that is kept in 8 bits. For the last two rows, five more were refused: a size check that lets through one bin too many, or twice as many bins, a single sample of 0 or of 32766, and two samples that are both 1.0.

## The move to tinymind-rs 0.8.0

The proofs of 0.7.0 are kept under the tag [`tinymind-rs-v0.7.0`](https://github.com/danmcleran/tinymind-rattle/tree/tinymind-rs-v0.7.0). Three functions changed in 0.8.0, all of which run on the host. Each now refuses input that it used to take:

| Function | For 0.7.0 | For 0.8.0 |
|---|---|---|
| [`boxes_always_valid`](#boxes-that-are-never-empty) | Right if every middle is finite, the tables rise and no half size is below 0 | Right if each table rises or falls |
| [`build_diag_gaussian_anomaly`](#from-real-scales-to-integer-settings) | Gives tables for any fit | Gives tables, or nothing for a fit that can't have any. It is proved which |
| [`build_gaussian_anomaly`](#from-real-scales-to-integer-settings) | Refuses a pivot that isn't above 0, and a matrix that no power of two fits | Also refuses a scale, a weight, a pivot or an offset that isn't usable |

For the two builders, 14 breaks were refused, and so were three false contracts. Among the breaks are a test for a NaN that looks at the scale instead of the least variance, a test of the first component's variances for every component, a first feature that isn't tested, a pivot or an offset that may be infinite, and offsets that stop at 2²⁹ instead of 2³⁰. The false contracts are that a weight of 0 is refused, that an infinite one isn't, and that an offset is tested without its last product. Two more were refused only because the proof spells those definitions out, which shows nothing. The breaks of the box check are in [its section](#boxes-that-are-never-empty).

## The move to tinymind-rs 0.9.0

The proofs of 0.8.0 are kept in the commit [`f692697`](https://github.com/danmcleran/tinymind-rattle/tree/f692697). Version 0.9.0 moves much of the crate into more and smaller files, and turns several copies of the same code into one:

- **One recurrent network.** `ElmanNetwork`, `LstmNetwork` and `GruNetwork` are names for one type, with [one contract and one proof](#networks-with-gates-lstm-and-gru). Two new theorems join it to the contract of [the Elman network's inference copy](#the-recurrent-network-and-its-inference-copy).
- **One feed-forward network.** `MultilayerPerceptron` and `InferencePerceptron` are [stacks of two layers](#the-trainable-network-and-its-inference-copy).
- **One set of 16x8 layers.** Those with [32-bit biases](#int16-layers-with-32-bit-biases) are the same code as those with 64-bit ones.

These functions do something else now, or are new:

| Function | For 0.8.0 | For 0.9.0 |
|---|---|---|
| [The builders that take a scale or a range](#from-real-scales-to-integer-settings) | Settings for any input, or nothing in a few cases | Settings, or an error for input that fits nothing. It is proved which |
| [`build_dense`](#from-real-scales-to-integer-settings) | | A whole int8 layer from real weights. Every number is proved |
| [`RangeObserver`](#from-real-scales-to-integer-settings) and `per_channel_symmetric_scales` | Leave a NaN out | Give a NaN |
| [`from_f64`, `to_f64`](#the-same-through-floating-point) of all number types | | The operations are proved, not that `from_f64` gives the nearest value |
| [`QLearner`](#the-update-of-a-q-value) | Keeps its setting if a new one is refused | Also gives an error. A new state that the environment doesn't have counts 0 |
| [`RmsProp`](#the-adaptive-optimizers) in fixed point | A default epsilon of one raw unit | That of `Adam` |
| The windowed pools | Accept a map without rows or columns | Refuse it |
| `QKMeansAnomalyTrainer`'s [weights](#finding-anomalies) | A feature that never varied gets the largest one | Its variance counts as at least 1/12 |
| How a Q format is printed | The raw word | The number, such as `1.5`. It is proved that this never panics, but not that the digits are right |

For these changes, 30 breaks were refused. Among them are a value rounded away from zero from a quarter on, a NaN that is lost, a check for infinities that lets everything through, a learning rate of 1 that is refused, an action that isn't checked, a recurrent network whose bias takes the place of its inputs, two gates of an LSTM swapped, a weight scale without the absolute value or over 128, an unusable scale that is accepted, a column of weights read as a row, one scale for all biases, a least variance of 1/24, and one that doesn't grow with the samples. Six more were refused only because they changed the names that the proof uses, which shows nothing. Two wrong digits in a printed number were accepted, since no contract speaks of the digits.

**One mistake in the copy got past the proofs.** 0.9.0 refuses a learning rate or discount that is a NaN. When the copy was moved to it, that line kept its old form, which lets a NaN through, and the contract described the old form too. So the proof passed. A unit test of tinymind-rs failed, and code and contract are now right. After that, every line that is new in 0.9.0 and that the copy writes in another way was compared once more by hand, and no other difference in what they do was found.

## The move to tinymind-rs 0.10.0

tinymind-rs 0.10.0 changes how the functions are called. For settings that fit together it computes the same as before. All proofs, tests and comparisons passed on its very commit, [`5dc908dc`](https://github.com/danmcleran/tinymind-rs/commit/5dc908dc), before it was released. The contracts that changed:

| Function | For 0.9.1 | For 0.10.0 |
|---|---|---|
| [The setters of the networks, and the optimizers' `new`](#settings-that-are-checked) | Any number was taken, by a setter or as a public field | Give an error for one out of range. It is proved which, and that nothing changes then |
| [The builders that take a scale or a range](#from-real-scales-to-integer-settings) | A scale and a zero point are two arguments, and so are the ends of a range | A `Quantization`, and one range. A start above the end is refused, as before |
| The int16 builders | Zero points and limits are `i16` | They are `i32`, and one that `i16` can't hold becomes the nearest one it can |
| `build_reconstruction_error` | Learns from its arguments which type the tensors have | Refuses a zero point that the type can't hold |
| [`fold_batch_norm`](#from-real-scales-to-integer-settings) | Folded a factor, mean or beta that isn't finite | Refuses it and changes nothing |
| [`QEmbedding::forward`](#layers-that-copy-and-pick) | Tells whether every token had a row | Names the first token that has none, and its position |
| [`QStreamingQuantile::new`, `QAbstentionGate::new`](#the-abstention-gate-and-two-training-helpers) | Nothing if a setting is out of range | An error that names the first such setting |

Twenty-one breaks in the new code were refused, each planted on its own. Among them are a limit that isn't compared with the setting, an infinite learning rate that is accepted, two setters that change each other's rate, an error that names the wrong setting, settings checked in another order, a batch norm's weights scaled by the wrong filter's factor, its means checked in place of its betas, a range of one value that is refused, and an epsilon that is doubled before it is checked. Ten more were refused only because they changed the names that the proof uses, which shows nothing, so each was planted once more in a form that keeps the names.

The lines that are new here and that the copy writes in another way were compared by hand as well, since [a mistake can get past the proofs](#the-move-to-tinymind-rs-090).

## How much is covered

Of the 1,361 functions with code in this copy of tinymind-rs, 1,342 have a contract that says something about their result, or 99%. So do 521 of the 522 public functions. The last one, `DenseParams::rust_source`, writes a layer as text.

The copy has about 170 functions more than tinymind-rs. Many are [constants that are functions here](what-rattle-needed). Others are parts of longer functions, methods that a trait needs for a proof, and what `derive` writes there.

| | Functions with a contract |
|---|---|
| All | 1,342 of 1,361 (99%) |
| Without the modules that turn real numbers into settings (`int8::calibration`, `int16x8::calibration`) | 1,229 of 1,244 (99%) |
| Those modules alone | 113 of 117 |

The count takes in functions of traits, whose contract is that of the trait, and leaves out tests and what macros and `derive` write. A contract that a trait has, but that says nothing for a certain type, doesn't count for that type. A generic function counts if its contract says something for one of its types.

The count was corrected twice on December 29, 2026. It had missed 42 functions whose contract is that of one of the library's own traits, such as `Add` and `Default`. And it had counted 27 whose contract says nothing for their type: 24 for `f32` and `f64`, and three of a Q-learning network. For a few hours this page therefore said 91% where 89% was right. A third correction, on the same day, added 22 that it had missed, all with a trait's contract: those of the tensor types, and those that a macro writes for the networks of one to eight layers. The 96% that this page gave before was 97%.

The count says how many functions have a contract, and not how much each contract says: some say all there is to say about a result, and a few only one property. The sections above tell which. Every function, with a contract or without, is proved to be memory safe.

The nineteen that have none: sixteen that print a value or write one as text, two that compare networks, and the conversion of a `CalibrationError` into an `io::Error`.

## What is trusted

The [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#what-is-trusted) lists it in full. In short: AnTT's kernel, Rattle's front end (which lowers source to MIR), the semantics and the theorems' statements, its models of x86 and Linux, the `rattle` executable, and Bazel. Here, also `sync.sh` and `rewrite.py`, which decide what source Rattle sees.

## Next

- **Contracts that say more.** Those of Q-learning with a network [promise less](#q-values-from-a-network) than those with a table.
- **More goldens.** 53 integration tests run. Most of the rest run a whole example and read its output files, which needs Bazel data and `crate_env`.
