#!/usr/bin/env bash
# Builds smoke/src/main.rs with Rattle and with rustc, runs both and diffs their output,
# once with two roundings, the default, and once with `--cfg tinymind_single_rounding`.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out

compare() { # name, target in smoke/, flags for rustc
    (cd smoke-cargo && RUSTFLAGS="$3" CARGO_TARGET_DIR="target/$1" cargo run --quiet) > "out/$1.rustc.txt"
    bazel build "//smoke:$2"
    "bazel-bin/smoke/$2" > "out/$1.rattle.txt"
    diff -u "out/$1.rustc.txt" "out/$1.rattle.txt"
    echo "$1: same output ($(wc -l < "out/$1.rattle.txt") lines)"
}
compare two_roundings smoke ""
compare one_rounding smoke_once "--cfg tinymind_single_rounding"

# If the kinds gave the same numbers here, the second comparison would show nothing.
echo "lines that differ between the kinds: $(diff out/two_roundings.rustc.txt out/one_rounding.rustc.txt | grep -c '^>')"
