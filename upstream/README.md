# Ledger of proposed changes to tinymind-rs

What the proofs turned up in tinymind-rs itself. Each entry has a patch that proposes the fix. None has been applied there.

**No proof has found a wrong result in tinymind-rs, and none needs a change to its code.** So far there are two corrections to text.

| Patch | File | What |
|---|---|---|
| `0001-sqrt-test-comment` | `src/qformat.rs` | A comment in a test says that the root of a value near 1, in a format with one integer bit, doesn't fit and wraps. It always fits: it is rounded down, and [the proof](https://danmcleran.github.io/tinymind-rattle/what-is-proved#the-square-root) covers every value. |
| `0002-equivalence-doc` | `docs/equivalence.md` | The section on this experiment lists only the first proofs. |

Both are against `1c8d28e` (v0.4.8-1), and each applies alone:

```sh
cd ../tinymind-rs
git apply ../tinymind-rattle/upstream/0001-sqrt-test-comment.patch
```

## Not proposed

Some proofs needed a loop or a closure written in another way, because of limits of Rattle. Those rewrites give the same results, so tinymind-rs gains nothing from them. They are applied only to this repository's copy, by `patches/`, and [What Rattle needed](https://danmcleran.github.io/tinymind-rattle/what-rattle-needed#one-hand-patch) explains each.
