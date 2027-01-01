---
title: Getting started
layout: default
nav_order: 2
---

# Getting started
{: .no_toc }

1. TOC
{:toc}

## What you need

- x86-64 Linux with AVX2, the only target Rattle supports.
- 32 GiB of memory and about four to six hours to build Rattle's compiler, once. On 16 cores it took about two and a half.
- [rustup](https://rustup.rs), gcc, and [Bazelisk](https://bazel.build/install/bazelisk) installed as `bazel`.

## Clone the three repositories side by side

`MODULE.bazel` finds Rattle at `../rattle/rattle`, and `sync.sh` finds tinymind-rs at `../tinymind-rs`.

```sh
mkdir work && cd work
git clone https://github.com/anthropics/rattle.git
git clone https://github.com/danmcleran/tinymind-rs.git
git clone https://github.com/danmcleran/tinymind-rattle.git
```

This was tried with Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` and tinymind-rs at the tag `v0.10.0`, and is kept here under the tag `tinymind-rs-v0.10.0`. Rattle isn't maintained, so check out that commit of it if a later one breaks something. For the release 0.9.1, check out the tag `tinymind-rs-v0.9.1` in tinymind-rattle and `v0.9.1` in tinymind-rs. For 0.9.0, check out the tag `tinymind-rs-v0.9.0` in tinymind-rattle and `v0.9.0` in tinymind-rs. For 0.8.0, check out `f692697` in tinymind-rattle and the tag `v0.8.0` in tinymind-rs. For 0.7.0, the tags are `tinymind-rs-v0.7.0` and `v0.7.0`.

## Build Rattle's compiler

Rattle's compiler is written in Rattle, so it bootstraps from AnTT, its proof assistant, and then rebuilds itself until two builds match byte for byte. See [its instructions](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source).

```sh
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)   # leaves rattle/rattle/build/rattle
```

It may print notes such as "`f` stays a call in `g`": the optimizer chose not to inline a function. They are harmless.

## Build, prove and test

```sh
cd tinymind-rattle
./sync.sh                             # copy and rewrite tinymind-rs
bazel test //tinymind:tinymind_test   # prove the crate and run its 183 tests
bazel test //once:tinymind_test       # the same for a crate that rescales with one rounding
bazel test --jobs=4 //itests:self_contained   # 53 integration tests, 42 proved
./compare.sh                          # Rattle's smoke program against rustc's
```

The first build also checks Rattle's logic and standard library, which takes a few minutes. Fetch or build named targets: `bazel fetch --all` downloads Rust toolchains for every platform, well over 100 GB.

## Use the proved library in your own project

A project that Rattle builds can import this library, much as a Rust project imports a crate, and then be proved together with it. There is no package to download. Bazel takes the library from your checkout, so the steps above come first, `./sync.sh` included: it writes the sources, which aren't in this repository. For the same reason Bazel's `git_override` doesn't work here.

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

With `proved = True` the program is proved memory safe and free of undefined behavior, and so is the library under it. What it computes needs contracts of your own, in a `.rt` file. They can build on the library's contracts and definitions:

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

If Rattle can't prove a contract by itself, it prints the goal and its name, and you answer it. Here the contracts of `new` and `next_i32` are enough:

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

To rescale with one rounding, as `--cfg tinymind_single_rounding` does in a Cargo project, take `@tinymind_rattle//once:tinymind` in place of `@tinymind_rattle//tinymind`. All crates of a program have to take the same one.

The result is an ordinary x86-64 Linux program. Three limits:

- A crate from crates.io can't just be added: Rattle has to build its source, and may refuse some of it, as it did with this library. A call to C is possible, but Rattle takes the contract that you give it as an axiom, and no theorem covers the program then.
- A plain Rust project, built with `cargo`, can't import the proved copy. It uses [tinymind-rs](https://github.com/danmcleran/tinymind-rs) itself. The proofs are about an adapted copy that keeps more than 90% of its lines of code, built by Rattle, and not about what `rustc` makes of it.
- The conditions of [the contracts]({{ site.baseurl }}/what-is-proved) are yours to meet.

[Rattle's guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md) has more on contracts and proofs.

## Change what Rattle builds

| To | Run |
|---|---|
| Take part of the crate, with a generated `lib.rs` | `./sync.sh "qformat lut activation"`, or `./sync.sh slice` |
| Keep an edit to `tinymind/src/FILE` | `./sync.sh save FILE`, which writes a patch to `patches/` |
| Bring an edit into the crate for one rounding | `./sync.sh once`, which writes `once/src`. A save or a sync does it too. |
| Iterate faster on compile errors | `proved = False` in `tinymind/BUILD.bazel` and `smoke/BUILD.bazel` |
| Point at another checkout of tinymind-rs | `TINYMIND_RS=/path ./sync.sh` |

A sync overwrites `tinymind/src`, so save an edit first. A rewrite that applies to many files belongs in `rewrite.py` instead.
