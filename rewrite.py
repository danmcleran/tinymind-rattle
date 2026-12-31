#!/usr/bin/env python3
"""Mechanical rewrites that sync.sh applies to every copied file, before patches/.

    rewrite.py FILE...    rewrites each file in place

Rattle refuses a constant that depends on a generic parameter, such as
`const ZERO: Self` in `impl<const FRAC: u32>`, and a `const { .. }` block that
does. These rewrites turn each into code that runs and gives the same value:

- Each associated constant named in CONSTANTS becomes a function: a `const fn`
  where it was inherent, a plain `fn` in a trait or a trait's impl. Every
  `X::NAME` becomes `X::name()`.
- `const { .. }` becomes `{ .. }`, except as an array's repeated value.
- `[X::zero(); N]` becomes `{ let z = X::zero(); [z; N] }`, since an array's
  repeated value can't be a call that isn't const.
- `#[path = "../examples/..."]` in a test becomes `"examples/..."`: a `#[path]`
  can't leave the folder of its crate's root, so sync.sh copies examples/ there.
- A test in tests/ that reads its golden file as it runs, by `std::fs::read` or
  `read_to_string`, compiles it in by `include_str!`, so that it needs no files.
- An item that is only there for the documentation (`#[cfg(doc)]`,
  `#[cfg(doctest)]`) or for the `libm` feature, which Rattle doesn't build,
  is left out: a contract file takes no condition but `cfg(test)`.

So an assertion that rustc checked at compile time runs when the code does.
Comment lines are left alone. tinymind-rs itself keeps every compile-time check.
"""

import re
import sys

# The associated constants to turn into functions, and the function's name.
CONSTANTS = {
    "ZERO": "zero",
    "ONE": "one",
    "FIXED_BITS": "fixed_bits",
    "FORMAT_OK": "format_ok",
    "CHECK": "check_const",  # `check` is taken in int8/detection.rs.
    "STAGES": "stages",
    "BINS": "bins",
    "LEN": "flat_len",  # Arrays have a `len` of their own.
    "LABEL_OFFSET": "label_offset",
    "SELECTED_PER_CLASS": "selected_per_class",
    "UNPACKS_WEIGHTS": "unpacks_weights",
    "DECODES_WEIGHTS": "decodes_weights",
    "FORMAT": "format",  # The tests' sweeps/oracle.rs.
    "SAFE_SAMPLES": "safe_samples",
}

NAMES = "|".join(CONSTANTS)
# Indented, since one that is not is a constant of its own, which can stay.
DEFINITION = re.compile(rf"^(\s+)(pub(?:\([a-z]+\))? )?const ({NAMES}): ([^=;]+?)\s*(=|;)")
USE = re.compile(rf"::({NAMES})\b")
ITEM = re.compile(r"^(\s*)(?:pub(?:\([a-z]+\))? )?(?:unsafe )?(impl|trait)\b")
REPEATED = re.compile(r"\[+([A-Za-z_][\w:<>, ]*?::(?:zero|one)\(\));")
# `std::fs::read("tests/golden/..").unwrap()`, and with `CARGO_MANIFEST_DIR` before the path.
GOLDEN = re.compile(
    r'std::fs::(read|read_to_string)\(\s*(?:concat!\(\s*env!\("CARGO_MANIFEST_DIR"\),\s*"/|")'
    r'tests/(golden/[^"]+)"\s*(?:\)\s*)?\)\s*\.unwrap\(\)'
)
# The conditions of the items that are left out.
LEFT_OUT = re.compile(r'^\s*#\[cfg\((?:doc|doctest|all\(feature = "libm", .*\))\)\]\n', re.M)


def is_comment(line):
    return line.lstrip().startswith("//")


def enclosing(lines, at):
    """'trait', 'trait impl' or 'inherent', for the item around lines[at]."""
    indent = len(lines[at]) - len(lines[at].lstrip())
    for i in range(at - 1, -1, -1):
        m = ITEM.match(lines[i])
        if m and len(m.group(1)) < indent:
            if m.group(2) == "trait":
                return "trait"
            header = ""
            for line in lines[i:at]:
                header += line
                if "{" in line:
                    break
            return "trait impl" if re.search(r"\bfor\b", header) else "inherent"
    return "inherent"


def body_end(text, start):
    """The index of the `;` that ends the expression starting at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth == 0:
            return i
    raise ValueError("no end to the constant at %d" % start)


def definitions(lines):
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        m = None if is_comment(line) else DEFINITION.match(line)
        if not m:
            out.append(line)
            i += 1
            continue
        indent, vis, name, ty, kind = m.groups()
        context = enclosing(lines, i)
        function = CONSTANTS[name]
        if context == "inherent":
            head = f"{indent}{vis or ''}const fn {function}() -> {ty}"
        else:
            head = f"{indent}fn {function}() -> {ty}"
        if kind == ";":
            out.append(head + ";" + line[m.end():])
            i += 1
            continue
        rest = "".join(lines[i:])
        start = m.end()
        end = body_end(rest, start)
        body = rest[start:end].strip()
        tail = rest[end + 1:]
        consumed = rest[: end + 1].count("\n")
        out.append(f"{head} {{\n{indent}    {body}\n{indent}}}")
        # Keep what followed the `;` on its line.
        after = tail.split("\n", 1)[0]
        out.append(after + "\n")
        i += consumed + 1
    return out


def item_end(text, start):
    """The index just past the item that starts at text[start], with its line's end."""
    depth = 0
    for i in range(start, len(text)):
        depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(text[i], 0)
        closed = depth == 0 and text[i] == "}" and not text.startswith(";", i + 1)
        if closed or (depth == 0 and text[i] == ";"):
            return text.index("\n", i) + 1
    raise ValueError("no end to the item at %d" % start)


def without_left_out(text):
    while True:
        m = LEFT_OUT.search(text)
        if not m:
            return text
        text = text[: m.start()] + text[item_end(text, m.end()):]


def repeated(line):
    """`[X::zero(); N]` to `{ let z = X::zero(); [z; N] }`, outermost bracket first."""
    while True:
        m = REPEATED.search(line)
        if not m:
            return line
        start, depth = m.start(), 0
        for end in range(start, len(line)):
            depth += {"[": 1, "]": -1}.get(line[end], 0)
            if depth == 0:
                break
        else:
            return line  # Not closed on this line: leave it to the compiler.
        value = m.group(1)
        inner = line[start:end + 1].replace(value, "z", 1)
        line = line[:start] + "{ let z = " + value + "; " + inner + " }" + line[end + 1:]


def rewrite(text):
    text = without_left_out(text)
    text = GOLDEN.sub(
        lambda m: f'include_str!("{m.group(2)}")' + (".as_bytes().to_vec()" if m.group(1) == "read" else ""),
        text,
    )
    lines = text.splitlines(keepends=True)
    lines = "".join(definitions(lines)).splitlines(keepends=True)
    out = []
    for line in lines:
        if not is_comment(line):
            line = USE.sub(lambda m: "::" + CONSTANTS[m.group(1)] + "()", line)
            # Not in `[const { None }; N]`, which repeats a value that isn't Copy.
            line = re.sub(r"(?<!\[)\bconst \{", "{", line)
            line = line.replace('#[path = "../examples/', '#[path = "examples/')
            line = repeated(line)
        out.append(line)
    return "".join(out)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path) as f:
            text = f.read()
        with open(path, "w") as f:
            f.write(rewrite(text))
