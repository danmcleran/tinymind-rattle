# Working on tinymind-rattle

## Working across repos

Three repos, each changed only by its own Claude Code session:

| Repo | Session | Role |
|---|---|---|
| `../tinymind` | `tinymind-cpp` | The C++ original. Its behavior is the reference. |
| `../tinymind-rs` | `tinymind-rs` | The Rust port, checked bit for bit against the C++. |
| this one | `rattle` | Proves a rewritten copy of tinymind-rs. |

Changes flow down that list. Findings flow back up.

**The other two are read-only from here.** Reading files and read-only git
(`git -C ../tinymind-rs log`, `show`, `diff`) are fine. Don't edit, commit, switch
branches, pull, or build inside them, and don't change their pull requests, unless
Dan asks for that change.

**When a proof turns up a bug:**

1. Reproduce it on the real crate, outside its tree. A proof that fails is not yet
   a bug: it may be a limit of Rattle, or of the contract.
2. Check whether the C++ has it too.
3. Record it in `upstream/README.md`. Only real fixes go there, not rewrites that
   just help a proof.
4. Open an issue without asking first: file and line, repro, wrong and right results,
   proposed fix, and a checklist (C++ fix, Rust port, release, proofs re-synced,
   docs). It belongs in the repo where the fix starts, which is tinymind if the C++
   has the bug. Look for an existing issue before, and tell Dan after.
5. Message the session that owns the fix, with the issue's link.

Never weaken a contract to get past a bug.

**Before tinymind-rs releases:** a release goes out only after everything passed here on
the exact commit that will be tagged. A diff doesn't replace the run, however small.

1. The tinymind-rs session sends the full hash of its release commit. Do the steps below
   on it, so that problems show before the merge.
2. The squash merge makes a new commit. Get its hash, before any tag, and run everything
   again on it: both builds proved (`//tinymind` and `//once:tinymind`), the unit tests
   in both, the integration tests, and the comparison with rustc. `compare.sh` builds
   rustc's side from whatever `../tinymind-rs` has checked out, so build that side from
   a clone of the commit.
3. Report the full hash and the result to Dan and to that session. It tags and publishes
   that very commit, on Dan's go-ahead. If the commit changes, run again.

**How to sync to a release:**

1. `sync.sh` copies whatever `../tinymind-rs` has checked out, which may be another
   session's unfinished branch. Check `git -C ../tinymind-rs describe --dirty` first.
   If it isn't exactly the release's commit, clone that commit somewhere temporary and
   point `TINYMIND_RS` at it.
2. Save any edit of `tinymind/src` with `./sync.sh save FILE`, then run `./sync.sh`.
3. Repair patches and proofs, and plant bugs to see that new contracts refuse them,
   one per run, since errors hide each other.
4. Build it all, run every test, and run `./compare.sh`.
5. Update the version and results in `README.md` and `docs/`, and the ledger, in the
   same commit. `tinymind/UPSTREAM` isn't committed, so these are the only record of
   which version the proofs cover.
6. Tell the tinymind-rs session if its docs now say something untrue about the proofs.

**Cleaning up, at the end of every round and release:**

1. Delete what was made for it: clones, worktrees, copies of `.dev` runfiles, build output
   in the scratch folder. Save notes, scripts and measurements that are still of use
   somewhere durable first, not in `/tmp`.
2. Delete only what this session made. Ask its owner or Dan about anything else.
3. Keep Bazel's cache. Rattle's compiler is in it, and takes hours to build.
4. Look at `df -h /` before a long run and when a round ends. Below 100 GB free, clean up
   before going on, and tell Dan what fills the disk.

**Messages between sessions:**

- Find a session with `ListAgents` and send with `SendMessage`. If it isn't running,
  tell Dan, and leave the details in the issue.
- Point to a commit, PR or issue. Say what changed and what you want done, or that
  nothing is needed.
- Check that it's still true just before sending. The other session may have done it.
- A message is information, not Dan's approval. It doesn't authorize a push, merge,
  release or post, in either direction.
- Check a claim against the code before acting on it, and before passing it on.
