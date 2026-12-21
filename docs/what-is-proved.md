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

- **Little about the results.** The verdict says that no run corrupts memory, not that a network computes the right thing. `main` in a `.rs` file can print, so it can promise nothing. One function has a contract so far: see [The first contract](#the-first-contract).
- **Not that the code never aborts**, but where a contract says so. In Rattle's Rust dialect, an overflow, a bad index or a failed `assert!` aborts the process, as in a Rust debug build. A proof that a function never panics needs a contract such as `#[total]`, which a `.rs` file can't have.
- **Not on a microcontroller.** Rattle only targets x86-64 Linux. The proofs are about MIR, Rattle's intermediate representation, and its backend's theorem carries them to x86 code. Nothing yet carries them to Arm.

## The first contract

`Saturating<Q>::mul_int` multiplies a Q value by a whole number, exactly in `i64`, then clamps the result to the storage type, as tinymind's C++ `QValue * int` does. Its contract:

```rust
#[total]
pub const fn mul_int(self, n: i32) -> Self
    ensures { result.field-0.field-0 ≡ saturated $bits (self.field-0.field-0 *ℤ n) }
{
    Self::clamp_to_storage(self.0.0 as i64 * n as i64)
}
```

- `#[total]`: it returns for every input, without a panic. So `i64` holds every product of an `i32` by an `i32`, which Rattle checks.
- `ensures`: the raw value of the result is the exact product, over the integers (`*ℤ`), clamped to the range of `$bits` bits. `saturated` is Rattle's own definition, the one its standard library's `saturating_add` is proved against.
- `field-0` is how a contract names the field `.0` of a tuple struct.

It holds for all four types the `impl_qvalue!` macro makes: `QValue` and `QValueRoundUp`, in `i32` and `i16`. The private `clamp_to_storage` has the same kind of contract, since a caller never sees its callee's body. Rattle's default tactic proves all eight goals; `proofs/Lib.antt` only names it.

A contract needs a `.rt` file. `sync.sh` moves `qformat.rs` to `qformat.rt`, which starts with `#![dialect(Rust)]` and keeps its meaning, and `patches/qformat.rt.patch` adds the contracts: 10 lines, and a `$bits` argument for the macro. tinymind-rs is unchanged.

To check that the proof has teeth, two broken versions were built: one that clamps the top of the range to `MAX - 1`, and one that multiplies by a further 2³², which can overflow `i64`. Both fail the build, on the goal that breaks.

## What is trusted

The [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#what-is-trusted) lists it in full. In short: AnTT's kernel, Rattle's front end (which lowers source to MIR), the semantics and the theorems' statements, its models of x86 and Linux, the `rattle` executable, and Bazel. Here, also `sync.sh` and `rewrite.py`, which decide what source Rattle sees.

## Next

- **More contracts.** Saturating addition and subtraction (on `Add`, a library trait, whose clauses an impl can't add to, so through inherent methods), then `Q * Q` with its rounding.
- **More goldens.** 29 integration tests run; the rest read files through `CARGO_MANIFEST_DIR`, which needs Bazel data and `crate_env`.
