#!/usr/bin/env bash
# Builds smoke/src/main.rs with Rattle and with rustc, runs both and diffs their output.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out

(cd smoke-cargo && cargo run --quiet) > out/rustc.txt
bazel build //smoke
bazel-bin/smoke/smoke > out/rattle.txt

if diff -u out/rustc.txt out/rattle.txt; then
    echo "same output ($(wc -l < out/rattle.txt) lines)"
fi
