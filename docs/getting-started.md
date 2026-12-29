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

This was tried with Rattle at `3237c1496bb7566637d2bacf51c67d8c984d4e56` and tinymind-rs at `69ca8537`, five commits after `v0.6.3`. Rattle isn't maintained, so check out that commit if a later one breaks something.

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
bazel test //tinymind:tinymind_test   # prove the crate and run its 144 tests
bazel test --jobs=4 //itests:self_contained   # 53 integration tests, 43 proved
./compare.sh                          # Rattle's smoke program against rustc's
```

The first build also checks Rattle's logic and standard library, which takes a few minutes. Fetch or build named targets: `bazel fetch --all` downloads Rust toolchains for every platform, well over 100 GB.

## Change what Rattle builds

| To | Run |
|---|---|
| Take part of the crate, with a generated `lib.rs` | `./sync.sh "qformat lut activation"`, or `./sync.sh slice` |
| Keep an edit to `tinymind/src/FILE` | `./sync.sh save FILE`, which writes a patch to `patches/` |
| Iterate faster on compile errors | `proved = False` in `tinymind/BUILD.bazel` and `smoke/BUILD.bazel` |
| Point at another checkout of tinymind-rs | `TINYMIND_RS=/path ./sync.sh` |

A sync overwrites `tinymind/src`, so save an edit first. A rewrite that applies to many files belongs in `rewrite.py` instead.
