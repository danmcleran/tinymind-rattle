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
| `sync.sh` | Copies tinymind-rs's `src/` into `tinymind/src/` (ignored by git), then applies `rewrite.py` and `patches/` |
| `rewrite.py` | The mechanical changes Rattle needs, applied to every file (see [Results](#results)) |
| `patches/` | Hand edits, one patch per file, named `int8__conv.rs.patch` for `src/int8/conv.rs` |
| `tinymind/` | The `rattle_library` crate `tinymind` and `tinymind_test`, its `#[test]` functions, both proved |
| `smoke/` | A proved `rattle_binary` that exercises the Q formats, activations and `rand`, and prints raw values |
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
tinymind-rs at `v0.4.8`. Rattle isn't maintained, so check out that commit if a
later one breaks something. `TINYMIND_RS=/path ./sync.sh` points the sync elsewhere.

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
./compare.sh                          # same output as rustc?
```

The first build also checks Rattle's logic and standard library, which takes a
few minutes. `./sync.sh slice`, or a list of modules such as
`./sync.sh "qformat lut"`, takes part of the crate with a generated `lib.rs`.

To work around something Rattle refuses, edit `tinymind/src/FILE`, then
`./sync.sh save FILE` to keep the edit as a patch. A sync overwrites
`tinymind/src`, so save first. For faster iteration on compile errors, set
`proved = False` in the BUILD files.

## Results

With Rattle at `3237c149` and tinymind-rs `v0.4.8`, on a 16-core machine:

- **The whole crate builds proved**, with the `std` feature, in under two minutes
  once Rattle's own library is checked (about three more the first time).
  The verdicts rest on no axioms. Proved means memory safe and free of undefined
  behavior: no contracts are written yet, so nothing is proved about results.
- **All 131 of tinymind's unit tests pass** under Rattle, as under rustc,
  including those that use floats with Rattle's own `exp` and `tanh`.
  The golden tests in tinymind-rs's `tests/` aren't run here.
- **The smoke program prints the same 103 lines** built by Rattle as by rustc.

What it took:

- **`@rattle//library/std` as a dependency, even for `#![no_std]` code.**
  Rattle's `core` has no `fmt`, and a `.rs` root that depends on `std` reads
  `core::` as `std::`. Its tests' constants call `const fn`s, so the crate needs
  `const_eval = True` too.
- **No constant that depends on a generic parameter** ([Rattle's limits](https://github.com/anthropics/rattle/blob/main/rattle/tests/dialect/README.md#limits)).
  `rewrite.py` turns the associated constants that do (`ZERO`, `ONE`,
  `FIXED_BITS`, the `CHECK`s, ...) into functions, every `const { .. }` block
  into a plain block, and `[V::ZERO; N]` into `{ let z = V::zero(); [z; N] }`.
  So checks that rustc runs at compile time, such as a valid Q format or a
  tree with nodes, run when the code does instead. tinymind-rs itself keeps them.
- **One hand patch:** two `QScoreHistogram`/`QTemporalUncertainty` constructors
  in `int8/uncertainty.rs` stop being `const fn`, since they now call a trait's
  `zero()`.

The rewritten sources still compile with rustc, and pass the same 131 tests.

## License

MIT, as tinymind-rs is: see [LICENSE](LICENSE). Rattle itself is Apache-2.0, and
none of its files are in this repository.
