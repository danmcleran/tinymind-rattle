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

- **Nothing about the results.** The verdict says that no run corrupts memory, not that a network computes the right thing. `main` in a `.rs` file can print, so it can promise nothing, and tinymind's functions have no contracts yet.
- **Not that the code never aborts.** In Rattle's Rust dialect, an overflow, a bad index or a failed `assert!` aborts the process, as in a Rust debug build. A proof that a function never panics would need a contract such as `never_panics`, which a `.rs` file can't have.
- **Not on a microcontroller.** Rattle only targets x86-64 Linux. The proofs are about MIR, Rattle's intermediate representation, and its backend's theorem carries them to x86 code. Nothing yet carries them to Arm.

## What is trusted

The [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md#what-is-trusted) lists it in full. In short: AnTT's kernel, Rattle's front end (which lowers source to MIR), the semantics and the theorems' statements, its models of x86 and Linux, the `rattle` executable, and Bazel. Here, also `sync.sh` and `rewrite.py`, which decide what source Rattle sees.

## Next

- **Contracts.** Move a function to a `.rt` file and say what it computes, for instance that `Saturating<Q16_16>` addition clamps to the format's range, then prove it.
- **Goldens.** Run the golden tests in tinymind-rs's `tests/`, which need their own Bazel rules.
