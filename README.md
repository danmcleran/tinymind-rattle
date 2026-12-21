# tinymind-rattle

An experiment: build [tinymind-rs](https://github.com/danmcleran/tinymind-rs), a
`no_std` neural-network library for embedded Rust, with
[Rattle](https://github.com/anthropics/rattle), a Rust-like language whose compiler
proves programs memory safe (and more, given contracts), without changing either
repository. This is a personal experiment, not affiliated with the Rattle project.

> [!WARNING]
> Rattle is a research preview: unmaintained, and not security audited. A build
> with `proved = False`, as here at first, comes with no guarantees at all, and
> even safe code can corrupt memory. Don't use what this builds for anything real.

Rattle reads `.rs` files in its Rust dialect, so tinymind's sources go in as they
are. Overflow, a bad index and the like then abort at run time, as in a Rust debug
build, instead of leaving a proof goal. Rattle builds only with Bazel, so this
folder is a Bazel module that names `../rattle/rattle` by `local_path_override`.

## Layout

| Path | What |
|---|---|
| `sync.sh` | Copies tinymind-rs's `src/` into `tinymind/src/` (ignored by git) and applies `patches/` |
| `patches/` | One patch per file of tinymind-rs that Rattle needs changed, named `int8__conv.rs.patch` for `src/int8/conv.rs` |
| `tinymind/` | The `rattle_library` crate `tinymind`, unproved at first |
| `smoke/` | A `rattle_binary` that exercises the slice and prints raw values |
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
./sync.sh                 # default slice: qformat lut activation rand tree
bazel build //tinymind    # does Rattle compile it?
./compare.sh              # same output as rustc?
```

`./sync.sh all` takes the whole crate. A slice gets a generated `lib.rs`;
the whole crate keeps tinymind's own.

To work around something Rattle refuses, edit `tinymind/src/FILE`, then
`./sync.sh save FILE` to keep the edit as a patch. A sync overwrites
`tinymind/src`, so save first.

Once it compiles, set `proved = True` in `tinymind/BUILD.bazel` (and in
`smoke/BUILD.bazel`) to get the memory-safety proofs.

## What to expect

From Rattle's [dialect limits](https://github.com/anthropics/rattle/blob/main/rattle/tests/dialect/README.md#limits)
and [what is missing](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md#what-is-missing):

- **Constants computed from a generic parameter are refused.** They have to
  become functions. `qformat.rs` has several in its `impl<const FRAC: u32>`
  blocks (`FIXED_BITS`, `ZERO`, `ONE`, `FORMAT_OK`), and `int8/int4.rs`
  and `int8/palette.rs` have `UNPACKS_WEIGHTS` and `DECODES_WEIGHTS`.
- **Floats with `std` won't match the C++ bit for bit.** Rattle's `exp`, `tanh`
  and `ln` are its own, not glibc's, so the float goldens may differ.
  The Q formats and int8 should be unaffected.
- **No `include_bytes!`.** Some of tinymind's tests use it; the library itself doesn't.
- **Proofs of very large crates may hit AnTT's step limit.** Prove a slice before the whole crate.

## License

MIT, as tinymind-rs is: see [LICENSE](LICENSE). Rattle itself is Apache-2.0, and
none of its files are in this repository.
