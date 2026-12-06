"""UI convention check: CSS spacing uses the shared scale.

    python -m cuss.stylecheck <styles dir>            # report
    python -m cuss.stylecheck <styles dir> --write    # rewrite in place
    python -m cuss.stylecheck <styles dir> --check    # exit 1 if anything to fix

Every hard-coded padding / margin / gap value from 2px to 48px becomes the
nearest step of the CUSS spacing scale, written as its token (ties go to the
smaller step, so the UI only ever gets tighter). Left alone: 0, auto,
negatives, em/%, hairlines under 2px, and anything already using var() or
calc(). Matches declarations anywhere on a line, so both one-rule-per-line CSS
(FUK) and one-line rules (DAMMIT) are covered.

The scale's tokens must exist in the app's variables.css:
--spacing-2xs 2px, -xs 4, -xs-sm 6, -sm 8, -md 12, -lg 16, -xl 24, -2xl 32, -3xl 48.
"""

from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

SCALE = {2: "--spacing-2xs", 4: "--spacing-xs", 6: "--spacing-xs-sm", 8: "--spacing-sm",
         12: "--spacing-md", 16: "--spacing-lg", 24: "--spacing-xl", 32: "--spacing-2xl",
         48: "--spacing-3xl"}
_STEPS = sorted(SCALE)
_DECL = re.compile(r"(?<![\w-])((?:padding|margin|gap|row-gap|column-gap)(?:-[a-z]+)*)(\s*:\s*)"
                   r"([^;{}]+?)(\s*[;}])")
_NUM = re.compile(r"^(\d*\.?\d+)(rem|px)$")
_REM_PX = 16


def snap_token(tok: str) -> str | None:
    """`0.4rem` -> `var(--spacing-xs-sm)`; None when the token is left alone."""
    m = _NUM.match(tok)
    if not m:
        return None
    px = float(m.group(1)) * (_REM_PX if m.group(2) == "rem" else 1)
    if px < 1.5 or px > 48:
        return None
    best = min(_STEPS, key=lambda s: (abs(s - px), s))   # nearest; ties to the smaller step
    return f"var({SCALE[best]})"


def sweep(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Return (new text, [(old value, new value), ...])."""
    changes: list[tuple[str, str]] = []

    def fix(m: re.Match) -> str:
        value = m.group(3)
        if "var(" in value or "calc(" in value:
            return m.group(0)
        new = " ".join(snap_token(t) or t for t in value.split())
        if new == value:
            return m.group(0)
        changes.append((value, new))
        return f"{m.group(1)}{m.group(2)}{new}{m.group(4)}"

    return _DECL.sub(fix, text), changes


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    paths = [a for a in args if not a.startswith("--")]
    if len(paths) != 1:
        print(__doc__)
        return 2
    write, check = "--write" in args, "--check" in args
    counts: collections.Counter = collections.Counter()
    where: list[str] = []
    for f in sorted(Path(paths[0]).rglob("*.css")):
        text, changes = sweep(f.read_text(encoding="utf-8"))
        if changes:
            where.append(f"{f}: {len(changes)}")
            counts.update(changes)
            if write:
                f.write_text(text, encoding="utf-8")
    total = sum(counts.values())
    print(f"spacing declarations {'rewritten' if write else 'to fix'}: {total}")
    for line in where:
        print("  " + line)
    for (old, new), n in counts.most_common(20):
        print(f"  {n:4}  {old}  ->  {new}")
    return 1 if check and total else 0


if __name__ == "__main__":
    sys.exit(main())
