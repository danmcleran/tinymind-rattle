# tinymind-rattle

An experiment: build [tinymind-rs](../tinymind-rs) with [Rattle](../rattle/rattle)
without changing either repository.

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

## Use

Needs `../rattle/rattle/build/rattle` (from `./bootstrap.sh`) and Bazelisk as `bazel`.

```sh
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

From Rattle's [dialect limits](../rattle/rattle/tests/dialect/README.md#limits)
and [what is missing](../rattle/rattle/docs/REFERENCE.md#what-is-missing):

- **Constants computed from a generic parameter are refused.** They have to
  become functions. `qformat.rs` has several in its `impl<const FRAC: u32>`
  blocks (`FIXED_BITS`, `ZERO`, `ONE`, `FORMAT_OK`), and `int8/int4.rs`
  and `int8/palette.rs` have `UNPACKS_WEIGHTS` and `DECODES_WEIGHTS`.
- **Floats with `std` won't match the C++ bit for bit.** Rattle's `exp`, `tanh`
  and `ln` are its own, not glibc's, so the float goldens may differ.
  The Q formats and int8 should be unaffected.
- **No `include_bytes!`.** Some of tinymind's tests use it; the library itself doesn't.
- **Proofs of very large crates may hit AnTT's step limit.** Prove a slice before the whole crate.
