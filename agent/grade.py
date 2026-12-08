"""Grade agent answers against agent/evals.yaml (deterministic, no LLM).

Usage:
    python -m agent.grade agent/demo_queries.md      # grade the recorded live answers
    python -m agent.grade answers/                    # or a folder of <eval id>.md / .txt files

demo_queries.md is split on its '## ' sections; section N is matched to the eval whose
query text appears in it. Exit code is non-zero if any check fails, so this can gate CI
whenever the catalog or the prompt changes.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

EVALS = Path(__file__).with_name("evals.yaml")


def normalise(text: str) -> str:
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    text = text.replace("’", "'").replace(" ", " ").replace(" ", " ")
    text = re.sub(r"(\d)\s*-\s*(\d)", r"\1-\2", text)   # "15 – 40" -> "15-40"
    return re.sub(r"[ \t]+", " ", text)


def check(answer: str, case: dict) -> list[str]:
    text = normalise(answer)
    fails = []
    for item in case.get("must_include", []):
        ok = (re.search(item[3:], text, re.I) if item.startswith("re:")
              else normalise(item).lower() in text.lower())
        if not ok:
            fails.append(f"missing: {item}")
    for item in case.get("must_not_include", []):
        bad = (re.search(item[3:], text, re.I) if item.startswith("re:")
               else normalise(item).lower() in text.lower())
        if bad:
            fails.append(f"should not contain: {item}")
    return fails


def load_answers(src: Path, cases: list[dict]) -> dict[str, str]:
    if src.is_dir():
        return {p.stem: p.read_text(encoding="utf-8") for p in src.iterdir() if p.suffix in {".md", ".txt"}}
    sections = re.split(r"\n(?=## )", src.read_text(encoding="utf-8"))
    out = {}
    for case in cases:
        q = normalise(case["query"]).lower()
        for sec in sections:
            if q in normalise(sec).lower():
                out[case["id"]] = sec
                break
    return out


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    src = Path(argv[0]) if argv else Path(__file__).with_name("demo_queries.md")
    cases = yaml.safe_load(EVALS.read_text(encoding="utf-8"))
    answers = load_answers(src, cases)
    failed = 0
    for case in cases:
        ans = answers.get(case["id"])
        fails = ["no answer found"] if ans is None else check(ans, case)
        status = "PASS" if not fails else "FAIL"
        failed += bool(fails)
        n = len(case.get("must_include", [])) + len(case.get("must_not_include", []))
        print(f"{status}  {case['id']:<20} {n} checks" + ("" if not fails else "  -> " + "; ".join(fails)))
    print(f"\n{len(cases) - failed}/{len(cases)} eval cases passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
