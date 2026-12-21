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

- **Little about the results.** The verdict says that no run corrupts memory, not that a network computes the right thing. `main` in a `.rs` file can print, so it can promise nothing. Only some fixed-point operations have a contract so far: see [The contracts](#the-contracts).
- **Not that the code never aborts**, but where a contract says so. In Rattle's Rust dialect, an overflow, a bad index or a failed `assert!` aborts the process, as in a Rust debug build. A proof that a function never panics needs a contract such as `#[total]`, which a `.rs` file can't have.
- **Not on a microcontroller.** Rattle only targets x86-64 Linux. The proofs are about MIR, Rattle's intermediate representation, and its backend's theorem carries them to x86 code. Nothing yet carries them to Arm.

## The contracts

These operations on tinymind's fixed-point Q values are proved to compute the right raw value, and never to panic, for every input:

| Operation | Proved result |
|---|---|
| `a + b`, `a - b` on `QValue` | The exact sum or difference, wrapped to the storage width |
| `a + b`, `a - b` on `Saturating` | The exact sum or difference, clamped to the storage type |
| `Saturating::mul_int(n)` | The exact product, clamped |
| `Saturating::div_int(n)` | The exact quotient, rounded toward zero, clamped. Dividing by zero gives the largest value for a positive dividend, the smallest for a negative one, and 0 for 0 |

Each holds for `QValue` and `QValueRoundUp`, in `i32` and `i16`, and for any number of fractional bits: Rattle proves a generic function once, for every `FRAC`, so Q16.16 and Q8.8 are two cases of many.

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

### Where the operators' contracts are

`+` and `-` come from the library traits `Add` and `Sub`, and an impl can't add clauses to a trait. So the patch moves each operator's body to a private method, `sum` or `difference`, which has the contract, and the operator only calls it:

```rust
#[total]
const fn sum(self, rhs: Self) -> Self
    ensures { result.field-0 ≡ wrapped $bits (self.field-0 +ℤ rhs.field-0) }
{
    Self(self.0.wrapping_add(rhs.0))
}
```

That last step, from `+` to `sum`, you check by reading one line. Code that uses `+` on a generic value type doesn't see the contract yet.

### How they are proved

Rattle's default tactic proves every goal, so `proofs/Lib.antt` only names it. Two private helpers, `clamp_to_storage` and `div_by_zero`, have contracts of their own, since a caller never sees its callee's body.

A contract needs a `.rt` file. `sync.sh` moves `qformat.rs` to `qformat.rt`, which starts with `#![dialect(Rust)]` and keeps its meaning, and `patches/qformat.rt.patch` adds the contracts. tinymind-rs is unchanged.

To check that the proofs have teeth, six functions were broken on purpose, such as a wrapping sum that saturates, a subtraction with its operands swapped, and a division that doesn't clamp. Rattle refused all six, in all four types, each on the goal that breaks. It had refused two broken versions of `mul_int` before that.

### Compared with Kani

tinymind-rs already has [Kani](https://github.com/model-checking/kani) proofs that these sums and products wrap and clamp as they should, for six formats. Rattle's cover every format at once, and its verdict reaches the machine code. For `Saturating::div_int`, Kani only checks that it never panics, so the proof of its result is new.

## What is trusted

The [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#what-is-trusted) lists it in full. In short: AnTT's kernel, Rattle's front end (which lowers source to MIR), the semantics and the theorems' statements, its models of x86 and Linux, the `rattle` executable, and Bazel. Here, also `sync.sh` and `rewrite.py`, which decide what source Rattle sees.

## Next

- **More contracts.** `Q * Q` with its rounding, the integer square roots, then the int8 dot product that every dense layer rests on.
- **More goldens.** 29 integration tests run; the rest read files through `CARGO_MANIFEST_DIR`, which needs Bazel data and `crate_env`.
