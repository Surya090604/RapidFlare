"""The recorded live agent answers must pass the eval suite, and the grader must catch bad answers."""
from pathlib import Path

import yaml

from agent.grade import EVALS, check, load_answers

ROOT = Path(__file__).resolve().parents[1]
CASES = {c["id"]: c for c in yaml.safe_load(EVALS.read_text(encoding="utf-8"))}


def test_recorded_answers_pass_evals():
    answers = load_answers(ROOT / "agent" / "demo_queries.md", list(CASES.values()))
    assert set(answers) == set(CASES), f"missing answers for {set(CASES) - set(answers)}"
    failures = {cid: check(answers[cid], CASES[cid]) for cid in CASES}
    assert not any(failures.values()), failures


def test_grader_catches_invented_price_and_lead_time():
    bad = "The AGX Orin 64GB (275 TOPS) costs $1,999 per unit with a lead time of 8 weeks. Ask Sales."
    fails = check(bad, CASES["q5_out_of_scope"])
    assert any("should not contain" in f for f in fails)


def test_grader_catches_super_mode_trap():
    bad = ("The Jetson AGX Orin 32GB gives you 241 TOPS, which fits your 40 W budget. "
           "Power 15–40 W, Super 15–60 W, 200 TOPS base, 80 °C TTP. "
           "NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1")
    assert check(bad, CASES["q1_lookup"])


def test_grader_catches_blank_read_as_no():
    bad = "No, the EAC-2100 does not have Wi-Fi. Neousys says 22 TOPS (dense) vs 32 from NVIDIA; not stated why."
    assert check(bad, CASES["backup_blank_vs_no"])
