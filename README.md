# tinymind-rattle

An experiment: build [tinymind-rs](https://github.com/danmcleran/tinymind-rs), a
`no_std` neural-network library for embedded Rust, with
[Rattle](https://github.com/anthropics/rattle), a Rust-like language whose compiler
proves programs memory safe (and more, given contracts), without changing either
repository. This is a personal experiment, not affiliated with the Rattle project.

Site: <https://danmcleran.github.io/tinymind-rattle/>

> [!WARNING]
> Rattle is a research preview: unmaintained, and not security audited. Its
> proofs rest on a trusted base (see its
> [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md)),
> and a build with `proved = False` comes with no guarantees at all, where even
> safe code can corrupt memory. Don't use what this builds for anything real.

Rattle reads `.rs` files in its Rust dialect, so tinymind's sources go in as they
are. Overflow, a bad index and the like then abort at run time, as in a Rust debug
build, instead of leaving a proof goal. Rattle builds only with Bazel, so this
folder is a Bazel module that names `../rattle/rattle` by `local_path_override`.

## Layout

| Path | What |
|---|---|
| `sync.sh` | Copies tinymind-rs's `src/` into `tinymind/src/` and its `tests/` into `itests/src/` (both ignored by git), then applies `rewrite.py` and `patches/` |
| `rewrite.py` | The mechanical changes Rattle needs, applied to every file (see [Results](#results)) |
| `patches/` | Hand edits and contracts, one patch per file, named `int8__conv.rs.patch` for `src/int8/conv.rs` |
| `upstream/` | A ledger of what the proofs turned up in tinymind-rs, with patches for the settled ones |
| `tinymind/` | The `rattle_library` crate `tinymind` and `tinymind_test`, its `#[test]` functions, both proved. `specs/` and `proofs/` hold what the contracts say and need. |
| `itests/` | tinymind-rs's integration tests, but for those that read an example's files, each a crate with its test |
| `once/` | The crate as `--cfg tinymind_single_rounding` compiles it, with the specs and proofs of `tinymind/` |
| `smoke/` | A proved `rattle_binary` that exercises the Q formats, activations, `rand` and a few int8 layers, and prints raw values |
| `smoke-cargo/` | The same `smoke/src/main.rs`, built by rustc against the real crate |
| `compare.sh` | Runs both builds of the smoke program and diffs their output |

## Setup

The three repositories have to sit side by side, since `MODULE.bazel` finds
Rattle at `../rattle/rattle` and `sync.sh` finds tinymind-rs at `../tinymind-rs`:

```sh
mkdir work && cd work
git clone https://github.com/anthropics/rattle.git
git clone https://github.com/danmcleran/tinymind-rs.git
git clone https://github.com/danmcleran/tinymind-rattle.git
```

This was tried with Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` and
tinymind-rs at the tag `v0.10.0`, and is kept here under the tag
`tinymind-rs-v0.10.0`. Rattle isn't maintained, so
check out that commit of it if a later one breaks something. For the release 0.9.1,
check out the tag `tinymind-rs-v0.9.1` here and `v0.9.1` there. For 0.9.0, the tags
are `tinymind-rs-v0.9.0` and `v0.9.0`. For 0.8.0, check out `f692697`
here and the tag `v0.8.0` there, and for 0.7.0
`tinymind-rs-v0.7.0` here and `v0.7.0` there. `TINYMIND_RS=/path ./sync.sh` points
the sync elsewhere.

Rattle's compiler has to be built from source first, which takes four to six hours
and 32 GiB of memory on x86-64 Linux with AVX2. See
[its instructions](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source);
in short:

```sh
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)   # leaves rattle/rattle/build/rattle
```

You also need [Bazelisk](https://bazel.build/install/bazelisk) installed as `bazel`,
and Rust for the reference build.

## Use

```sh
cd tinymind-rattle
./sync.sh                             # the whole crate
bazel test //tinymind:tinymind_test   # prove the crate and run its tests
bazel test //once:tinymind_test       # the same, rescaling with one rounding
bazel test --jobs=4 //itests:self_contained   # its integration tests, against tinymind (C++)
./compare.sh                          # same output as rustc?
```

The first build also checks Rattle's logic and standard library, which takes a
few minutes. `./sync.sh slice`, or a list of modules such as
`./sync.sh "qformat lut"`, takes part of the crate with a generated `lib.rs`.

To work around something Rattle refuses, edit `tinymind/src/FILE`, then
`./sync.sh save FILE` to keep the edit as a patch. A sync overwrites
`tinymind/src`, so save first. For faster iteration on compile errors, set
`proved = False` in the BUILD files.

## Use the proved library in your own project

A project that Rattle builds for x86-64 Linux can import this library, much as a
Rust project imports a crate, and then be proved together with it. There is no
package to download: Bazel takes the library from your checkout. So go through
[Setup](#setup) and run `./sync.sh` first, which writes the sources. They aren't
in this repository, so Bazel's `git_override` doesn't work here.

Put your project next to the three repositories, for example in `work/my_app`:

`MODULE.bazel`

```python
module(name = "my_app")

bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../rattle/rattle")

bazel_dep(name = "tinymind_rattle")
local_path_override(module_name = "tinymind_rattle", path = "../tinymind-rattle")
```

`BUILD.bazel`

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "my_app",
    proved = True,
    deps = [
        "@rattle//library/std",
        "@tinymind_rattle//tinymind",
    ],
)
```

`src/main.rs`

```rust
mod draws;

fn main() {
    println!("{}", draws::first_draw(1));
}
```

With `proved = True` the program is proved memory safe and free of undefined
behavior, and so is the library under it. What it computes needs contracts of your
own, in a `.rt` file. They can build on the library's contracts and definitions:

`src/draws.rt`

```rust
use tinymind::rand::GlibcRand;

ghost { from RattleIntegers.Integer use pos };
ghost { from Rattle.tinymind.specs use rand };

/// The first number that glibc's `rand` gives after `srand(seed)`.
pub fn first_draw(seed: u32) -> i32
    ensures { result ≡ pos (rand seed 0) }
{
    let mut rng = GlibcRand::new(seed);
    rng.next_i32()
}
```

If Rattle can't prove a contract by itself, it prints the goal and its name, and
you answer it. Here the contracts of `new` and `next_i32` are enough:

`proofs/Lib.antt`

```
from RattleGenerated.Prelude use ThisTarget

mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.my_app.crate.needs use draws-first_draw-returns-goal

pub draws-first_draw-returns {𝓁} : draws-first_draw-returns-goal {𝓁}
draws-first_draw-returns known = (known.next_i32.ensures.value known.args.seed 0 known.new-rng.ensures.value).0
```

Then build and run it:

```sh
bazel build //:my_app     # 8 minutes the first time, on 16 cores
./bazel-bin/my_app        # 1804289383, as glibc's rand() gives after srand(1)
```

The result is an ordinary x86-64 Linux program. Three limits:

- A crate from crates.io can't just be added: Rattle has to build its source, and
  may refuse some of it, as it did with this library. A call to C is possible, but
  Rattle takes the contract that you give it as an axiom, and no theorem covers the
  program then.
- A plain Rust project, built with `cargo`, can't import the proved copy. It uses
  [tinymind-rs](https://github.com/danmcleran/tinymind-rs) itself. The proofs are
  about an adapted copy that keeps more than 90% of its lines of code, built by
  Rattle, and not about what `rustc` makes of it.
- The conditions of [the contracts](https://danmcleran.github.io/tinymind-rattle/what-is-proved)
  are yours to meet.

[Rattle's guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)
has more on contracts and proofs.

## Results

With Rattle at `3237c149` and tinymind-rs 0.10.0 (`5dc908dc`), on a
16-core machine:

- **The whole crate builds proved**, with the `std` feature, in about six minutes
  once Rattle's own library is checked (about three more the first time).
  The verdicts rest on no axioms. Proved means memory safe and free of undefined
  behavior. Of results, only the contracts below are proved.
- **All 183 of tinymind's unit tests pass** under Rattle, as under rustc,
  including those that use floats with Rattle's own `exp` and `tanh`.
- **The smoke program prints the same 113 lines** built by Rattle as by rustc,
  with two roundings and with one.
- **53 of tinymind-rs's integration tests pass**, so what Rattle builds matches
  tinymind (C++) bit for bit on them, but for three float tables that need a
  `sin` and a `cos`, whose last bits differ. 42 of the 53 test crates are proved
  too; for the other eleven, Rattle can't generate a proof yet, or checking it
  needs more than 62 GB. `itests/BUILD.bazel` says which and why, and which tests
  are left out: most of those run a whole example and read its files.
- **Fixed-point contracts are proved.** These never panic, and return the exact
  result over the integers, rounded, then wrapped or clamped to the storage type.
  Each holds in `i32` and `i16`, with any valid number of fractional bits:

  | Operation | Result |
  |---|---|
  | `+`, `-` on `QValue`, `QValueRoundUp` | Wrapped |
  | `+`, `-` on `Saturating` | Clamped |
  | `*` on `QValue` | Rounded down, then wrapped |
  | `*` on `QValueRoundUp` | Rounded to nearest, ties up, then wrapped |
  | `*` on `Saturating` | Rounded as the format inside does, then clamped |
  | `/` on `QValue`, `QValueRoundUp` | Rounded toward zero, then wrapped; by zero, the bound for the dividend's sign |
  | `/` on `Saturating` | The same, clamped instead of wrapped |
  | `mul_round_toward_zero`, `mul_round_nearest` | Rounded toward zero, or to nearest with ties away from zero, then wrapped, or clamped on `Saturating` |
  | `sqrt` | The root, rounded down, which always fits; 0 for 0 and below |
  | `Saturating::mul_int` | Clamped |
  | `div_int` | Rounded toward zero, then wrapped, or clamped on `Saturating`; by zero, the bound for the dividend's sign |

  For example:

  ```rust
  #[total]
  pub const fn mul_int(self, n: i32) -> Self
      ensures { result.field-0.field-0 ≡ saturated $bits (self.field-0.field-0 *ℤ n) }
  ```

  `saturated` is Rattle's own spec of a saturating result; `tinymind/specs/` has the
  ones of rounding and of roots. Rattle's default tactic proves most goals, and
  `Rounding.antt` and `Newton.antt` in `tinymind/proofs/` have the lemmas for the
  rest. An impl can't add clauses to the library's `Add`, `Sub`, `Mul` and
  `Div`, so the contracts of `+`, `-`, `*` and `/`, and of `sqrt`, are on private
  methods that these only call. A contract needs a `.rt` file, so `sync.sh` moves `qformat.rs` to
  `qformat.rt` in Rattle's Rust dialect, which keeps its meaning, and
  `patches/qformat.rt.patch` adds the contracts. Breaking any of these functions
  makes the build fail, as it should.
- **An integer square root is proved.** `sqrt_u64`, which layer norm and test-time
  adaptation use, returns the exact floor of the root for all 2^64 inputs, and
  always ends without a panic:

  ```rust
  #[total]
  pub(crate) fn sqrt_u64(mut x: u64) -> u64
      ensures { (result * result ≤ x) × (x < (result + 1) * (result + 1)) }
  ```

  Its loops need invariants, which are in `tinymind/proofs/`.
- **Exact integer math is proved.** The roots and rounded quotients that feature
  extraction, the audio front end and test-time adaptation use return the exact
  result, rounded as documented, and never panic.
- **The int8 dot product is proved.** `dot_with_zero_point`, the sum that every
  int8 dense layer rests on, returns the exact sum for up to 65,793 inputs, the
  most that tinymind-rs compiles, and never panics for those. `dot_rows4`, which
  does four rows at a time, gives the same four sums.
- **The int8 rescaling is proved.** `Requantizer::apply`, which turns a layer's
  32-bit sum into its 8-bit output, never panics and returns what gemmlowp's two
  roundings, the zero point and the clamp give, for every sum and every
  requantizer. So does the faster form that the layers prepare.
- **Int8 addition, subtraction and multiplication are proved.** Each element is what
  the definition gives, from lookup tables or directly, also written over an input and with a
  smaller second input that repeats.
- **Uncertainty scores are proved.** The two scores are what their definitions say, and the
  conformal threshold is the first bin that holds enough scores.
- **Concatenation and padding are proved.** `QConcat`, `QConcatSlice` and `QPad2D`, of any
  size, put every channel and pixel in the right place.
- **Checksums and packed weights are proved.** The CRC-32 matches its definition for
  data of any length, and weights packed as 4-bit numbers come back as they were.
- **The int16 rescaling is proved.** The step that turns a 64-bit sum into a 16-bit
  output has four forms in the code, for different sums and processors. All four
  give the exact result that TFLite defines.
- **Whole int8 dense layers are proved.** `QDense::forward` and
  `QDensePerChannel::forward`, for layers of any size up to that limit, never
  panic and return for every output the dot product plus its bias, held within 32
  bits and rescaled as above.
- **Batch normalization is proved.** `QBatchNorm1D` and `QBatchNorm2D`, of any
  size, rescale, offset and clamp every value with its channel's parameters.
- **The int16 dense layers are proved.** `int16x8::QDense` and `QDensePerChannel`, of any
  size, give the dot product plus the bias, rescaled. Adding 255 products at a time in 32
  bits never overflows.
- **Convolution is proved.** `QConv2D` and `QConv2DPerChannel`, for any size, channels,
  kernel, stride and padding, give the bias plus each window's products, rescaled.
- **Depthwise convolution is proved.** `QDepthwiseConv2D` does the same for each channel
  with its own filter, on all three of its paths, and the arm that the code calls
  unreachable is.
- **Pointwise convolution is proved.** `QPointwiseConv2D` and its per-channel form give
  every pixel what the int8 dense layer gives, whether the code takes filters and pixels
  one, two or four at a time.
- **Layer norm is proved.** `QLayerNorm1D`, for rows of any length up to 2³¹ − 1, gives
  the rounded mean and variance, the inverse square root, and each item scaled, shifted
  and clamped by them.
- **Pooling is proved.** `QMaxPool2D` and `QAvgPool2D`, with and without padding,
  and `QGlobalAvgPool2D`, of any size, give the maximum or the rounded mean of every
  window.
- **Packed trees are proved.** `QCompactTree::predict` ends at the leaf that the
  splits lead to, and gives 0 for a malformed tree. `is_valid` accepts exactly
  the trees whose inputs, leaves and later nodes exist.
- **Bilinear resizing is proved.** `QResizeBilinear2D`, for images of any size
  that it accepts, gives the exact mix of the four pixels around each place,
  rounded.
- **The int16 convolutions are proved.** `int16x8::QConv2D` and
  `QConv2DPerChannel`, for every size, stride and padding that they accept. The
  path that runs two pixels and two filters at a time gives the same results as
  the plain one.
- **The int16 depthwise convolution is proved.** For every size, stride and
  padding that it accepts, on both of its paths. Where it sums in 32 bits, the
  sum is exact.
- **The int16 layers with 32-bit biases are proved.** The five layers of
  `int16x8::acc32`, dense and convolutional, for every size that they accept.
  Each output is the bias plus the exact products, held within 32 bits once, at
  the end, and rescaled.
- **The int8 softmax is proved.** For every row of 1 to 511 inputs and any
  settings, `QSoftmax` gives exactly what a short definition of TensorFlow
  Lite's integer softmax gives, with each rounding and limit. The sum never overflows.
  Each share is within 1/256 of the true softmax, and a larger input never gets a
  smaller one.
- **The int8 LSTM and GRU cells are proved.** `QLstmCell` and `QGruCell`, for
  any number of inputs and units, give every unit exactly what a short
  definition of the step gives. All gates read the state from before the step,
  and with up to 65,793 inputs and units nothing overflows.
- **Two int8 layers over a sequence are proved.** `QLstmSequence`, for any
  number of steps, gives exactly what a short definition of one step gives when
  repeated. `QSvdf` moves every filter's history by one entry per frame, and
  each output comes from its own filters.
- **The int8 state-space layers are proved**, the plain one and the one with an
  input gate, for any number of channels and steps. Each channel depends only on
  itself, and a stream can be cut anywhere without changing its outputs.
- **The integer conversions between int8 and the Q formats are proved**, in both
  directions and for every Q format of the crate. Results that are too large stop
  at the end of the range.
- **The conversions through floats are proved**, each operation rounded as IEEE
  754 says. `f64` holds every value of a Q format exactly, and `f32` every value
  of a 16-bit one, and both give the same value back. In a 32-bit format, that
  holds through `f32` for raw words of at most 24 bits, all that an `f32` has.
- **The int16 softmax is proved.** For every row that the code accepts and any
  settings, each share is exactly what the two tables define, and a larger input
  never gets a smaller share.
- **The int16 sigmoid and tanh are proved.** For every input, multiplier
  and shift, both give the exact value that the table defines. Unless the
  multiplier is negative, a larger input never gives a smaller output.
- **The int16 pools are proved.** Maximum, average and global average over 16-bit
  values, for any size, with and without padding. The proof turned up a bug in
  tinymind-rs, fixed in 0.4.9: past 65,535 pixels, the average's sum overflowed
  silently. [`upstream/`](upstream/README.md) has the history.
- **The int16 addition is proved.** `int16x8::QAdd` has four loops, three of them
  shortcuts for some settings. All give what TFLite defines, for tensors of any
  size, in place or not. The interpolated table `apply_lut` is proved too.
- **General and transposed convolution are proved.** `QConv2DGeneral`, with any
  dilation and groups, gives the bias plus each window's products, rescaled.
  `QConvTranspose2D` gives the products of every tap and pixel that meet at an
  output, which is how TensorFlow Lite defines it.
- **The convolutions with packed weights are proved.** `QConv2DInt4`,
  `QDepthwiseConv2DInt4`, `QConv2DPalettized` and `QDepthwiseConv2DPalettized`,
  for every size, stride and padding that they accept. Unpacking the weights
  first and reading them from the packed stream give the same results.
- **A network's inference copy is proved to match it.** `InferencePerceptron`
  gives the outputs of the `MultilayerPerceptron` that it was made from, bit for
  bit, for any size. In fixed point nothing is assumed about the arithmetic or
  the crate's activations. Floats are assumed to give the same result for the same input.
- **The same holds for a recurrent network.** `InferenceElman` gives the outputs
  of the `ElmanNetwork` that it was made from, bit for bit, for any size and at
  every step of a sequence that starts from zeros, on the same terms.
- **The LSTM and GRU networks' steps are proved.** Since 0.9.0 they and the Elman
  network are one type, with one contract and one proof. Every step of `LstmNetwork`
  and `GruNetwork`, of any size, gives what the written equations say, gate by
  gate and in their order, and changes no weight.
- **The tables of tanh and sigmoid are proved.** In every Q format that has them,
  `Tanh` and `Sigmoid` give the exact interpolation between two entries of their
  table, for every input. A larger input never gives a smaller output.
- **The tables hold the right values.** Every entry of the six tables for tanh,
  the sigmoid and `exp` is the real function's value at its input, cut to the
  format's fractional bits. The one exception is `exp` in Q8.8 from 4.875 on,
  which is too large for the format and gets its greatest number.
- **`Tanh`, `Sigmoid` and the softmax's `exp` are close to the real functions.**
  For every input, which for that `exp` is at most 0, they are off by at most 0.01
  in Q8.8. In Q16.16 it is 0.002 for tanh, 0.003 for the sigmoid and 0.0025 for
  `exp`.
- **The other tables hold the right values too.** Every entry of the three
  logarithm tables and of the uncertainty scores' sigmoid table is the nearest
  whole number to the real value. Those of the int16 sigmoid and softmax are within
  1.47 of theirs. The base-2 logarithms, the sigmoids, the int16 tanh, and the int16
  softmax's `exp` and reciprocal, all come with a proved bound on their error.
- **The int16 softmax is close to the true one.** Each share is within
  (10 + 5 n y) / 32,768 of the true share y, for n inputs, and the shares add up to
  1 within (11 + n / 2) / 32,768.
- **The classification head's softmax is close to the true one.** In Q16.16 each
  probability is within 0.0025 (1 + n y) and one step of the true probability y, for
  n classes, and in Q8.8 within 0.01 (1 + n y) and one step.
- **`Relu` and the softmax's `exp` are proved.** In the Q formats, `Relu` gives
  `max(0, x)`, and `softmax_exp` the exact interpolation in its table, or 0 from
  -6 down. Writing that contract turned up a bug in tinymind-rs, fixed in
  0.4.12: for logits very far apart, the softmax gave wrong probabilities.
- **The classification head's softmax is proved.** For Q8.8 with up to 127
  classes and Q16.16 with up to 32,767, `probabilities` gives exactly each `exp`
  over the sum of them all, however far apart the logits are. Each is from 0 to
  1, a larger logit never gets a smaller one, and together they are at most 1.
- **The networks' error is proved.** `calculate_error` gives the mean of the
  squared differences, rounded down, or the format's greatest value if it doesn't
  fit, for all the networks that train.
- **The dense head is proved, training included.** For any size, `DenseHead`'s
  `feed_forward` gives each bias plus its weights times the inputs, limited to the
  format once at the end, `predict` the first largest of the exact sums, and
  `train` moves every weight and bias as the documentation says, by the deltas of
  the head as it was.
- **`argmax` and `clip_gradient` are proved.** In every Q format, `argmax` gives
  the place of the largest value, the first one on a tie, and `clip_gradient`
  the gradient cut off at its two bounds.
- **The predicted class is proved.** `predicted_class` gives the
  first largest of the output layer's sums, taken before the activation, for the
  feed-forward, Elman, LSTM and GRU networks and for stacks of up to eight layers.
- **The prototype head is proved.** `PrototypeHead::predict` gives the learned
  class whose prototype is nearest, the first one on a tie, also where a distance
  doesn't fit the format, and `learn` moves one prototype toward the input by the
  difference over the count.
- **Training the feed-forward network is proved.** For any size, one call of
  `MultilayerPerceptron::train` gives every neuron the delta and every weight the
  gradient that back-propagation defines, then clips, decays and moves each
  weight once, by the optimizer's rule.
- **Training the recurrent networks is proved.** The same for the `train` of
  `ElmanNetwork`, `LstmNetwork` and `GruNetwork`, of any size: every delta, gate
  by gate, every gradient, and one update of each weight.
- **Training a network of any depth up to eight layers is proved.** The same for
  `NeuralNetwork`, a stack of one to eight dense layers of any size: the forward
  pass, every layer's deltas from the layer after it, every gradient, and one
  update of each weight.
- **The optimizers' steps are proved:** gradient descent with momentum, Adam and
  RMSprop for fixed-point numbers and for `f32` and `f64`, weight decay, and step
  decay of the rate.
- **Q-learning's update is proved**, and so is its choice of an action: the best
  one, or a random one of those that the environment allows.
- **Reading weight files is proved.** A file is accepted exactly if its header,
  layout, size and both checksums fit, and no number is read past its end.
- **Uncertainty scores over time are proved.** `QTemporalUncertainty` compares a
  model's answer with its last few. Its scores are exactly what short definitions
  give.
- **Setting a network's weights is proved**, for all the networks and the dense head: every
  weight goes in its own place, and nothing else changes.
- **Attention is proved.** The five int8 self-attention layers (linear, with
  several heads, softmax, and the causal form of linear and softmax) give exactly
  what short definitions give, with each rounding and clamp. So do the two
  cross-attention layers, linear and softmax.
- **The builders of settings and tables are proved:** from real scales to
  multipliers, shifts, zero points, codes, lookup tables, windows, twiddles, filter
  banks, Gaussian models and whole dense layers, for every builder in the int8 and
  int16 `calibration` modules. Each result comes from the operations that a definition names,
  each rounded once. The tables of cosines and sines, for the FFTs, the Hann window
  and the cosine transform, are also proved to be within 0.501 of a step of the real
  functions, or at the greatest entry where those need more.
- **Training int8 layers is proved.** For the dense layer and for the pointwise,
  standard and depthwise convolutions, of any size and in every Q format, the
  deltas handed back, the bias steps and the weight steps are the exact sums,
  limited and rounded once where the definition says. So are the deltas that the
  max, average and global average pools hand back. The fast way to add and the
  exact one give the same result.
  With `f32` or `f64` deltas, the same steps are proved to be a written order of
  operations, each rounded once.
- **The FFT is proved.** `QFft1D`, for every power of two up to 2³¹, gives in
  each bin exactly what the textbook's recursive FFT gives, with each rounding
  and saturation. `QRFft1D` does the same for real samples, by packing them in
  pairs and splitting the result. Both always end, without a panic.
- **The log-mel spectrogram is proved**, from a frame of samples to the log energy
  of each band and the MFCCs, for every frame length. It gives exactly what a
  short definition gives, and no band's energy overflows. Both steps always end,
  without a panic, whatever the samples are.
- **Band energies are proved**, for vibration and other sensor signals: the log
  energy of each frequency band, the strongest bin and the mean bin are exactly
  what a short definition gives, and computing them always ends, without a panic.
- **The statistics of a window are proved**: the mean, rms, spread, peaks and zero
  crossings of a signal are exact up to one rounding, its skewness and kurtosis
  are within a few parts in 2³⁰ of exact before theirs, and nothing overflows.
- **The audio front end is proved.** `QMicroFrontend`, the port of TensorFlow Lite
  Micro's front end for keyword spotting, gives for each frame exactly the int8
  features that a short definition gives, for any settings. It always ends,
  without a panic.
- **Anomaly scores are proved**, and so is training them on the device. The
  k-means and both Gaussian scores and the autoencoder's error are exactly what
  short definitions give. The trainer moves only the nearest center, by the exact
  rounded step, and its sums never overflow.
- **Test-time adaptation is proved.** `QTtaAdapter` tracks a convolution's
  channels and moves their biases and scales, on integers alone. Its statistics,
  which it takes straight from the input, and the parameters that it makes are
  exactly what short definitions give. The variance is within 2/256 of the exact
  one, and every function returns.
- **Finding objects on a grid is proved.** From the scores of a FOMO network,
  `QFomoDecoder` finds exactly the groups of touching cells of one class, and
  reports the class, best score, size and center of the strongest ones. Its
  stack never overflows and its sums never wrap.
- **Finding objects with boxes is proved.** `QDetectionPostProcess` turns the
  output of an SSD detector into a list of boxes. In its fast and its regular
  form, for any size that it accepts, it reports exactly what a short definition
  of decoding, ranking and non-maximum suppression gives. The boxes and scores are
  floats, and each follows the operations of the code, with their rounding.
  `boxes_always_valid` is right when it says that no encoding gives an empty box,
  if each table rises or falls. Up to 0.7.0 it could be wrong: two bugs that
  [are fixed in 0.8.0](upstream/README.md#settled-in-080).
- **A Q table's reads and writes are proved**, and so are the packing of palette
  indices and the softmax table's index.
- **A dense layer with a palette is proved.** `QDensePalettized` gives what the
  plain dense layer gives for the decoded weights, for indices of 1 to 7 bits
  and any size.
- **Layers that copy and pick are proved.** `QEmbedding`, `QSlice`,
  `QTranspose`, `QResizeNearest2D`, `QReduceMax` and `QArgMax`, of any size, take
  every value from the right place. `QEmbedding` also reports a token that its
  table has no row for, and gives the code for 0 there.
- **The matrix product is proved.** `QBatchMatMul`, for matrices of any size,
  stored transposed or not, gives the exact sum of products at every place,
  rescaled.
- **Ensembles of trees are proved.** `QGbdt::scores` gives each class its base
  score and the leaves of its trees, and `predict` the first class with the
  greatest score.
- **A decision tree's walk is proved.** `QDecisionTree::predict` gives the value
  of the leaf that the splits lead to, also for malformed and cyclic trees.
  `is_valid` accepts exactly the trees whose inputs and children exist.
- **glibc's `rand` is proved.** `GlibcRand` gives the sequence that glibc's
  algorithm defines, for every seed and number of draws.
- **Other int8 steps are proved:** `qrelu`, `qrelu6`, `QPRelu` and `apply_lut`.
  See
  [What is proved](https://danmcleran.github.io/tinymind-rattle/what-is-proved).

What it took:

- **`@rattle//library/std` as a dependency, even for `#![no_std]` code.**
  Rattle's `core` has no `fmt`, and a `.rs` root that depends on `std` reads
  `core::` as `std::`. Its tests' constants call `const fn`s, so the crate needs
  `const_eval = True` too, as do the integration tests, which also need the
  `std` feature: many start with `#![cfg(feature = "std")]`.
- **No constant that depends on a generic parameter** ([Rattle's limits](https://github.com/anthropics/rattle/blob/main/rattle/tests/dialect/README.md#limits)).
  `rewrite.py` turns the associated constants that do (`ZERO`, `ONE`,
  `FIXED_BITS`, the `CHECK`s, ...) into functions, every `const { .. }` block
  into a plain block (but `[const { None }; N]`), `[V::ZERO; N]` into
  `{ let z = V::zero(); [z; N] }`, and a test's `#[path = "../examples/.."]`
  into a path inside its crate, where `sync.sh` copies `examples/`.
  So checks that rustc runs at compile time, such as a valid Q format or a
  tree with nodes, run when the code does instead. tinymind-rs itself keeps them.
- **Hand patches:** they add the contracts, and rewrite some loops and a few
  other lines for the sake of their proofs, which is
  [listed in full](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#hand-patches).
  Two `QScoreHistogram`/`QTemporalUncertainty` constructors
  in `int8/uncertainty.rs` stop being `const fn`, since they now call a trait's
  `zero()`. The patch of `int8.rs`, besides its contracts, settles two `cfg`s,
  which a `.rt` file can't have, writes two range checks as comparisons, and
  writes the loops of the dense layer in another way, for its proof. Those of
  the other layers and of `tree.rs` do the like.

With those two constructors and a constant in `int8/train.rs` changed too, the
rewritten sources still compile with rustc, and pass the same 144 tests.

## License

MIT, as tinymind-rs is: see [LICENSE](LICENSE). Rattle itself is Apache-2.0, and
none of its files are in this repository.
