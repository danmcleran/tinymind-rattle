---
title: "tinymind-rattle: tinymind-rs, built and proved with Rattle"
layout: default
nav_order: 1
nav_exclude: true
---

<img src="{{ site.baseurl }}/assets/tinymind_logo.png" alt="tinymind logo" width="160" style="display:block;margin:0 auto 1rem;">

# tinymind-rs, built and proved with Rattle
{: .fs-9 }

An experiment: build [tinymind-rs](https://danmcleran.github.io/tinymind-rs/), a `no_std` neural-network library for embedded Rust, with [Rattle](https://github.com/anthropics/rattle), a Rust-like language whose compiler proves programs memory safe, without changing either project.
{: .fs-6 .fw-300 }

[Getting started]({{ site.baseurl }}/getting-started){: .btn .btn-primary .fs-5 .mb-4 .mb-md-0 .mr-2 }
[What Rattle needed]({{ site.baseurl }}/what-rattle-needed){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[What is proved]({{ site.baseurl }}/what-is-proved){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[View on GitHub](https://github.com/danmcleran/tinymind-rattle){: .btn .fs-5 .mb-4 .mb-md-0 }

---

{: .warning }
Rattle is a research preview: unmaintained, and not security audited. Its proofs rest on a [trusted base](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md). Don't use what this builds for anything real.

## Results

With Rattle at `3237c149` and tinymind-rs [0.9.0](https://github.com/danmcleran/tinymind-rs/releases/tag/v0.9.0), on x86-64 Linux. These proofs are kept under the tag [`tinymind-rs-v0.9.0`](https://github.com/danmcleran/tinymind-rattle/tree/tinymind-rs-v0.9.0). The proofs of 0.8.0 are in the commit [`f692697`](https://github.com/danmcleran/tinymind-rattle/tree/f692697). The proofs of 0.7.0 are kept under the tag [`tinymind-rs-v0.7.0`](https://github.com/danmcleran/tinymind-rattle/tree/tinymind-rs-v0.7.0).

| | |
|---|---|
| **The whole crate builds proved** | About 40,000 lines, with the `std` feature, in about six minutes on 16 cores once Rattle's own library is checked. No axioms. |
| **All 174 unit tests pass under Rattle** | The same 174 that pass under rustc, including those that use floats with Rattle's own `exp` and `tanh`. |
| **53 integration tests pass** | Nearly all compare tinymind-rs, built by Rattle, with tinymind (C++). They match bit for bit, but for [three float tables]({{ site.baseurl }}/what-rattle-needed#tests). 42 of them are proved. |
| **Fixed-point contracts are proved** | Addition, subtraction, multiplication and division, wrapping or saturating, division by a whole number, and saturating multiplication by one never panic and return the exact result, rounded as the format says and wrapped or clamped, in every valid Q format. |
| **The products of training are proved** | The two that a training step rounds in other ways, toward zero and to nearest, are exact in the same sense. |
| **Two square roots are proved** | The integer square root that layer norm uses, for all 2⁶⁴ inputs, and the fixed-point one that Adam and RMSprop use, in every valid Q format, return the exact root, rounded down. |
| **Nearly every function says when it returns** | 942 of 1,416 return without a panic whatever their arguments, 305 of them if the operations of their types do. Another 374 state a condition for it, or only that they don't panic. Of the other 100, all but five are declarations without code. [Which](what-is-proved.md#which-functions-never-panic). |
| **Exact integer math is proved** | The roots and rounded quotients that feature extraction, the audio front end and test-time adaptation use return the exact result, rounded as documented, and never panic. |
| **The int8 dot product is proved** | The sum that every int8 dense layer rests on is exact with up to 65,793 inputs, the most that tinymind-rs now compiles. The faster form, four rows at a time, gives the same sums. |
| **The int8 rescaling is proved** | The step that turns a layer's 32-bit sum into its 8-bit output rounds, shifts and clamps exactly as gemmlowp's scheme says, for every sum and every scale. So does the faster form that the layers use. |
| **Int8 addition, subtraction and multiplication are proved** | Each element is what the definition gives, for any size and every setting: with one rounding per input, two, or lookup tables, written over an input, and with a smaller second input that repeats. |
| **Uncertainty scores are proved** | The two scores are what their definitions say, for any number of classes. The histogram's total is always the sum of its bins, and the conformal threshold is the first bin that holds enough scores. |
| **Uncertainty over time is proved** | The scores that compare a model's answer with its last few, their logarithm, entropy and cosine included, are exactly what short definitions give. |
| **Reading weight files is proved** | A file is accepted exactly if its header, layout, size and both checksums fit. The numbers are read from the right places and never past the end, and settings that the rescaling isn't defined for are refused. |
| **Concatenation and padding are proved** | `QConcat`, `QConcatSlice` and `QPad2D`, of any size, put every channel and pixel in the right place, and leave the other channels as they were. |
| **Checksums and packed weights are proved** | The CRC-32 matches its definition for data of any length. Weights packed as 4-bit numbers come back as they were, and a dense layer computes the exact result from them. |
| **The int16 rescaling is proved** | The step that turns a 64-bit sum into a 16-bit output has four forms in the code, for different sums and processors. All four give the exact result that TFLite defines, for every sum and every setting. |
| **Whole int8 dense layers are proved** | `QDense` and `QDensePerChannel`, of any size, give for every output the dot product plus its bias, held within 32 bits and rescaled as above. No row is skipped, and no bias or scale is one place off. |
| **Batch normalization is proved** | `QBatchNorm1D` and `QBatchNorm2D`, of any size, rescale, offset and clamp every value with its own channel's parameters. |
| **The int16 dense layers are proved** | `int16x8::QDense` and `QDensePerChannel`, of any size, give the dot product plus the bias, rescaled. Adding 255 products at a time in 32 bits never overflows. |
| **Convolution is proved** | `QConv2D` and `QConv2DPerChannel`, for any size, channels, kernel, stride and padding, give the bias plus each window's products, rescaled. The sums in blocks of eight products lose none. |
| **Depthwise convolution is proved** | `QDepthwiseConv2D` does the same for each channel with its own filter, on all three of its paths, and the arm that the code calls unreachable is. |
| **Pointwise convolution is proved** | `QPointwiseConv2D` and its per-channel form give every pixel what the int8 dense layer gives, whether the code takes filters and pixels one, two or four at a time. |
| **Layer norm is proved** | `QLayerNorm1D`, for rows of any length up to 2³¹ − 1, gives the rounded mean and variance, the inverse square root, and each item scaled, shifted and clamped by them. |
| **Pooling is proved** | `QMaxPool2D` and `QAvgPool2D`, with and without padding, and `QGlobalAvgPool2D`, of any size, give the maximum or the rounded mean of every window. Padding never counts. |
| **The matrix product is proved** | `QBatchMatMul`, for matrices of any size, stored transposed or not, gives the exact sum of products at every place, rescaled. |
| **Ensembles of trees are proved** | `QGbdt::scores` gives each class its base score and the leaves of its trees, and `predict` the first class with the greatest score. |
| **Packed trees are proved** | `QCompactTree::predict` ends at the leaf that the splits lead to, and gives 0 for a malformed tree, which can't make it run in circles. `is_valid` accepts exactly the trees whose inputs, leaves and later nodes exist. |
| **Bilinear resizing is proved** | `QResizeBilinear2D`, for images of any size that it accepts, gives the exact mix of the four pixels around each place, rounded. Nothing overflows, and the cast to `i8` never cuts anything off. |
| **The int16 convolutions are proved** | `int16x8::QConv2D` and `QConv2DPerChannel`, for every size, stride and padding that they accept. The path that runs two pixels and two filters at a time gives the same results as the plain one. |
| **The int16 depthwise layer is proved** | For every size, stride and padding that it accepts, on both of its paths. Where it sums in 32 bits, the sum is exact. |
| **The int16 layers with 32-bit biases are proved** | The five layers of `int16x8::acc32`, dense and convolutional, for every size that they accept. Each output is the bias plus the exact products, held within 32 bits once, at the end, and rescaled. |
| **The int8 softmax is proved** | For every row of 1 to 511 inputs and any settings, `QSoftmax` gives exactly what a short definition of TensorFlow Lite's integer softmax gives, with each rounding and limit. The sum never overflows, and nothing panics. Each share is [within 1/256 of the true softmax]({{ site.baseurl }}/what-is-proved#how-close-the-int8-softmax-is-to-the-true-one), and a larger input never gets a smaller one. |
| **The int8 LSTM and GRU cells are proved** | `QLstmCell` and `QGruCell`, for any number of inputs and units, give every unit exactly what a short definition of the step gives. All gates read the state from before the step, and with up to 65,793 inputs and units nothing overflows. |
| **Two int8 layers over a sequence are proved** | `QLstmSequence`, for any number of steps, gives exactly what a short definition of one step gives when repeated, each step from the states that the last one left. `QSvdf` moves every filter's history by one entry per frame, and each output comes from its own filters. |
| **State-space layers are proved** | Both int8 state-space layers, the plain one and the one with an input gate, give exactly what a short definition of one step gives when repeated. Each channel depends only on itself, and a stream can be cut anywhere without changing its outputs. They never panic. |
| **Conversions between int8 and Q formats are proved** | With integers only, in both directions, for one value or a buffer, and for every Q format of the crate. Results that are too large stop at the end of the range. The conversions through floating point are proved too, operation by operation, and there the proof turned up a [rounding bug]({{ site.baseurl }}/what-is-proved#rounding-an-f32-to-the-nearest-whole-number), fixed in 0.7.0. |
| **The builders of int8 and int16 settings are proved** | From real weights to a whole int8 dense layer, and from real scales to multipliers, shifts, zero points and codes: for requantizers, additions, LSTM and GRU cells, layer norm, 4-bit weights and more. Each result comes from the operations that a short definition names, each rounded once. `quantize_multiplier` is proved for every `f64`, subnormal, infinite or NaN. Those that need logarithms, powers or cosines are proved with Rattle's own math library, whose last bit may differ from another's. How close a setting is to the exact real number is not covered. |
| **The int16 softmax is proved** | For every row that the code accepts and any settings, each share is exactly what the two tables define. The sum never wraps, and a larger input never gets a smaller share. Each share is [close to the true softmax]({{ site.baseurl }}/what-is-proved#how-close-the-int16-softmax-is-to-the-true-one), by a bound that grows with the number of inputs. |
| **The int16 sigmoid and tanh are proved** | For every input, multiplier and shift, both give the exact value that the table defines. The curves are symmetric, and unless the multiplier is negative, a larger input never gives a smaller output. |
| **The int16 pools are proved** | Maximum, average and global average over 16-bit values, for any size, with and without padding. The proof turned up a [bug in tinymind-rs]({{ site.baseurl }}/what-is-proved#averages-of-any-size), fixed in 0.4.9: past 65,535 pixels, the average's sum overflowed silently. |
| **The int16 addition is proved** | `int16x8::QAdd` has four loops, three of them shortcuts for some settings. All give what TFLite defines, for tensors of any size, in place or not. The interpolated table `apply_lut` is proved too, and stays between two entries that are in order. |
| **General and transposed convolution are proved** | `QConv2DGeneral`, with any dilation and groups, gives the bias plus each window's products, rescaled, and is the plain convolution without them. `QConvTranspose2D` gives the products of every tap and pixel that meet at an output, which is how TensorFlow Lite defines it. |
| **The convolutions with packed weights are proved** | `QConv2DInt4`, `QDepthwiseConv2DInt4`, `QConv2DPalettized` and `QDepthwiseConv2DPalettized`, for every size, stride and padding that they accept. Unpacking the weights first and reading them from the packed stream give the same results. |
| **A network's inference copy is proved to match it** | `InferencePerceptron` gives the outputs of the `MultilayerPerceptron` that it was made from, bit for bit, for any size. In fixed point nothing is assumed about the arithmetic or the crate's activations. Floats are assumed to give the same result for the same input. |
| **The same holds for a recurrent network** | `InferenceElman` gives the outputs of the `ElmanNetwork` that it was made from, bit for bit, for any size and at every step of a sequence that starts from zeros, on the same terms. |
| **The LSTM and GRU networks' steps are proved** | Every step of `LstmNetwork` and `GruNetwork`, of any size, gives what the written equations say, gate by gate and in their order, and changes no weight. |
| **The tables of tanh and sigmoid are proved** | In every Q format that has them, `Tanh` and `Sigmoid` give the exact interpolation between two entries of their table, for every input. A larger input never gives a smaller output. |
| **The tables hold the right values** | Every entry of the tables for tanh, the sigmoid and `exp` is [the real function's value]({{ site.baseurl }}/what-is-proved#the-entries-are-the-values-of-the-functions) at its input, cut to the format. |
| **Tanh, sigmoid and `exp` are close to the real functions** | For every input (up to 0 for `softmax_exp`), `Tanh`, `Sigmoid` and `softmax_exp` are [off by at most 0.01]({{ site.baseurl }}/what-is-proved#how-close-the-results-are-to-the-real-functions) in Q8.8, and by 0.002, 0.003 and 0.0025 in Q16.16. |
| **The other tables hold the right values** | Every entry of the logarithm tables and the uncertainty scores' sigmoid table is the nearest number, and those of the int16 tables are within 1.47 steps. What is computed from them has [a proved bound on its error]({{ site.baseurl }}/what-is-proved#the-other-tables-and-what-is-computed-from-them). |
| **`Relu` and the softmax's `exp` are proved** | In the Q formats, `Relu` gives `max(0, x)`, and `softmax_exp` the exact interpolation in its table, or 0 from -6 down. Writing that contract turned up a [bug in tinymind-rs]({{ site.baseurl }}/what-is-proved#the-softmax-of-the-classification-head), fixed in 0.4.12: for logits very far apart, the softmax gave wrong probabilities. |
| **The classification head's softmax is proved** | For Q8.8 with up to 127 classes and Q16.16 with up to 32,767, `probabilities` gives exactly each `exp` over the sum of them all, however far apart the logits are. Each is from 0 to 1, a larger logit never gets a smaller one, and together they are at most 1. Each is [close to the true softmax]({{ site.baseurl }}/what-is-proved#how-close-the-probabilities-are-to-the-true-softmax), by a bound that grows with the number of classes. |
| **The networks' error is proved** | `calculate_error` gives the mean of the squared differences, rounded down, or the format's greatest value if it doesn't fit, for all the networks that train. |
| **The dense head is proved, training included** | For any size, `DenseHead`'s `feed_forward` gives each bias plus its weights times the inputs, limited to the format once at the end, `predict` the first largest of the exact sums, even where they don't fit the format, and `train` moves every weight and bias as the documentation says, by the deltas of the head as it was. |
| **`argmax` and `clip_gradient` are proved** | In every Q format, `argmax` gives the place of the largest value, the first one on a tie, and `clip_gradient` the gradient cut off at its two bounds. |
| **The predicted class is proved** | `predicted_class` gives the first largest of the output layer's sums, taken before the activation, for the feed-forward, Elman, LSTM and GRU networks and for stacks of up to eight layers. |
| **The prototype head is proved** | `PrototypeHead::predict` gives the learned class whose prototype is nearest, the first one on a tie, also where a distance doesn't fit the format. `learn` moves one prototype toward the input by the difference over the count, never past it or away from it, and changes nothing else. |
| **Training the feed-forward network is proved** | For any size, one call of `MultilayerPerceptron::train` gives every neuron the delta and every weight the gradient that back-propagation defines, then clips, decays and moves each weight once, by the optimizer's rule. |
| **Training the recurrent networks is proved** | The same for `ElmanNetwork`, `LstmNetwork` and `GruNetwork`, of any size: `train` gives every neuron, cell and gate the delta that the written equations say, every weight its gradient, and then updates each weight once. |
| **Training a network of any depth up to eight layers is proved** | The same for `NeuralNetwork`, a stack of one to eight dense layers of any size: the forward pass, every layer's deltas from the layer after it, every gradient, and one update of each weight. |
| **A step of gradient descent is proved** | For one connection, with clipping, momentum and acceleration. In the formats that wrap, the new weight is the exact one, wrapped once. |
| **Adam's and RMSprop's steps are proved** | For fixed-point numbers, `f32` and `f64`, each operation in its order and with its rounding, with Adam's bias correction. So are weight decay and step decay of the learning rate. |
| **Q-learning's update is proved** | `best_action` gives the first action with the largest Q value, or none if they all tie. `update_from_experience` stores the old value, faded by the learning rate, plus the rate times the reward and the discounted best future value. `take_action` returns only actions that the environment allows. |
| **Attention is proved** | The five int8 self-attention layers (linear, with several heads, softmax, and the causal form of linear and softmax) give exactly what short definitions give, with each rounding and clamp. In the causal ones, a token's row depends only on that token and those before it. |
| **Cross-attention is proved** | Both int8 layers that attend to another sequence, linear and softmax, give exactly what short definitions give. Each output row depends only on its own decoder row and the memory, and a cache that is only partly filled is never read past its end. |
| **Training int8 layers is proved** | For the dense layer and for the pointwise, standard and depthwise convolutions, of any size and in every Q format, the deltas handed back, the bias steps and the weight steps are the exact sums, limited and rounded once where the definition says. So are the deltas that the max, average and global average pools hand back. The fast way to add and the exact one give the same result. With `f32` or `f64` deltas, the same steps are proved to be a written order of operations, each rounded once. |
| **The FFT is proved** | `QFft1D`, for every power of two up to 2³¹, gives in each bin exactly what the textbook's recursive FFT gives, with each rounding and saturation. `QRFft1D`, for real samples, gives exactly that FFT of the packed samples, split into bins. The shortcut for the Cortex-M0+ is proved to change nothing. Both always end, without a panic. |
| **The log-mel spectrogram is proved** | The features that a speech model reads, from a frame of samples to the log energy of each band and the MFCCs, are exactly what a short definition gives, for every frame length. No band's energy overflows, and computing the energies and the MFCCs always ends, without a panic. How close the log's table is to the true logarithm is not covered. |
| **Band energies are proved** | The features of a vibration signal's spectrum, the log energy of each frequency band, the strongest bin and the mean bin, are exactly what a short definition gives. Computing them always ends, without a panic. |
| **The statistics of a window are proved** | The mean, rms, spread, peaks and zero crossings of a sensor signal are exact up to one rounding. Its skewness and kurtosis are within a few parts in 2³⁰ of exact before theirs. No window of samples makes any step overflow. |
| **The audio front end is proved** | `QMicroFrontend`, the port of TensorFlow Lite Micro's front end for keyword spotting, gives for each frame exactly the int8 features that a short definition gives, from the window through a 16-bit FFT, filter bank, noise suppression and gain control to the log. It holds for any settings, also where a sum wraps, and it always ends without a panic. |
| **Anomaly scores are proved, training included** | The k-means and both Gaussian scores and the autoencoder's error are exactly what short definitions give. The trainer moves only the nearest center, by the exact rounded step, and its sums never overflow, however long the stream is. |
| **Test-time adaptation is proved** | `QTtaAdapter` keeps a convolution's channels where they were on clean data when a sensor drifts, on integers alone. Its statistics, which it takes straight from the input, and the biases and scales that it makes are exactly what short definitions give. The variance is within 2/256 of the exact one, and every function returns. |
| **Finding objects on a grid is proved** | From a FOMO network's scores, `QFomoDecoder` finds exactly the groups of touching cells of one class, and reports the class, best score, size and center of the strongest ones. For every grid of up to 255 × 255 cells, its stack never overflows and its sums never wrap. |
| **Finding objects with boxes is proved** | `QDetectionPostProcess`, which turns the output of an SSD detector into a list of boxes, reports exactly what a short definition of decoding, ranking and non-maximum suppression gives, in its fast and its regular form, for any size that it accepts. The boxes and scores are floats, and each follows the operations of the code, with their rounding. [`boxes_always_valid`]({{ site.baseurl }}/what-is-proved#boxes-that-are-never-empty) is right when it says that no encoding gives an empty box, if each table rises or falls. |
| **A Q table's reads and writes are proved** | A write changes one value and nothing else. |
| **A dense layer with a palette is proved** | `QDensePalettized` gives what the plain dense layer gives for the decoded weights, for indices of 1 to 7 bits and any size. That includes decoding eight weights at a time from one 64-bit word. |
| **Layers that copy and pick are proved** | `QEmbedding`, `QSlice`, `QTranspose`, `QResizeNearest2D`, `QReduceMax` and `QArgMax`, of any size, take every value from the right place. `QEmbedding` also reports a token that its table has no row for, and gives the code for 0 there. |
| **A decision tree's walk is proved** | `QDecisionTree::predict` gives the value of the leaf that the splits lead to, and for a malformed or cyclic tree what the documentation says. `is_valid` accepts exactly the trees whose inputs and children exist. |
| **glibc's `rand` is proved** | tinymind-rs's copy of the generator, which repeats the C++ examples' runs, gives the sequence that glibc's algorithm defines, for all 2³² seeds and any number of draws. |
| **Steps of other int8 layers are proved** | ReLU, ReLU6, PReLU, and the lookup of a table's entry. |
| **Same output as rustc** | A smoke program that runs the Q formats, the activation tables and glibc's `rand` prints the same 103 lines either way. |
| **tinymind-rs is unchanged** | Its sources are copied and rewritten for Rattle, so rustc users keep every compile-time check. |

"Proved" here means memory safe and free of undefined behavior, for every input. Of the results, only those of the functions above are proved so far. 1,303 of the copy's 1,321 functions, or 99%, have a contract about their result ([how that is counted]({{ site.baseurl }}/what-is-proved#how-much-is-covered)). See [What is proved]({{ site.baseurl }}/what-is-proved).

## How it works

Rattle reads `.rs` files in its Rust dialect, in which overflow and a bad index abort, as in a Rust debug build. So tinymind's sources mostly go in as they are, and a sync script does the rest:

1. **Copy** tinymind-rs's `src/` into the Rattle crate.
2. **Rewrite** it mechanically (`rewrite.py`), for the few things Rattle refuses: [constants that depend on a generic parameter]({{ site.baseurl }}/what-rattle-needed).
3. **Patch** by hand what the rewrite can't do, add the contracts, and write [some loops another way]({{ site.baseurl }}/what-rattle-needed#hand-patches) for the sake of their proofs.
4. **Build** with Bazel, Rattle's build system, which proves the crate, runs its tests, and links a verified executable.

A Cargo project builds the same smoke program against the real crate, and `compare.sh` diffs the two outputs.
