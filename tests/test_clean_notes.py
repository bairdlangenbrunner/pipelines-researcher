"""clean_notes: the engine's messages leave the notes a person reads (Baird 2026-12-23, P2609)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_shard_coverage  # noqa: E402
from clean_notes import MACHINE_TEXT, clean_store, quiet_period, split_note  # noqa: E402
from merge_qc import independence_qc, validated_tier  # noqa: E402

SADDLEHORN = ("Clear the diameter. The expansion added pumps. [QC] independent=yes claimed on 0 surviving ref(s) from 0 "
              "publisher(s) -> no; tier high -> medium (0 surviving ref(s) from 0 publisher(s); high needs at least one surviving ref).")


def test_tier_arithmetic_goes_to_the_log():
    text, log = split_note(SADDLEHORN)
    assert text == "Clear the diameter. The expansion added pumps."
    assert len(log) == 1 and log[0].startswith("[QC] independent=yes")


@pytest.mark.parametrize("raw,want", [
    ("The line opened in 2011. [QC] dropped unverified ref(s).",
     "The line opened in 2011. A proposed source was left out because it could not be confirmed."),
    ("[reclass 2026-09-30: was DEAD_LINK; now REF_BLOCKED from verification statuses]", "The recorded source could not be opened."),
    ("See page 4. | ORCHESTRATOR 2026-09-15: the earlier pass read the wrong project.", "See page 4. The earlier pass read the wrong project."),
    ("Built 1998 [see page 4]. Nothing else.", "Built 1998 [see page 4]. Nothing else."),
])
def test_facts_stay_in_plain_words(raw, want):
    text, _ = split_note(raw)
    assert text == want
    assert split_note(text) == (text, [])       # a second pass changes nothing


def test_every_message_the_merge_writes_is_caught():
    _, _, a = independence_qc([], "high", True, "Fine.")
    _, b = validated_tier(["https://x.example/a"], [{"url": "https://x.example/a", "ok": True, "contains_value": True, "name_found": True}],
                          "medium", "Fine.", cls="REFS_ADDED", ref_col="Diameter [ref]")
    for n in (a, b):
        assert "[QC]" in n and split_note(n)[0] == "Fine."


def test_store_keeps_everything_but_the_notes():
    doc = {"resolutions": [{"project_id": "P1", "tier": "medium", "researcher_notes": SADDLEHORN,
                            "verifications": [{"url": "u", "note": "Page 3. [QC] dropped unverified ref(s)."}]}]}
    assert clean_store(doc) == 2 and clean_store(doc) == 0
    r = doc["resolutions"][0]
    assert r["tier"] == "medium" and len(r["qc_log"]) == 1 and not MACHINE_TEXT.search(r["researcher_notes"] + r["verifications"][0]["note"])


def test_a_shard_with_script_output_in_a_note_blocks():
    bad = {"fills": [{"ref_col": "Diameter [ref]", "researcher_notes": SADDLEHORN}]}
    assert any("script output" in f["why"] for f in check_shard_coverage.check_findings(bad))
    assert not check_shard_coverage.check_findings({"fills": [{"researcher_notes": "Clear the diameter."}]})


@pytest.mark.parametrize("rule,want", [
    ("4y->cancelled", "No news for four years, so treated as cancelled."), ("2y->shelved", "No news for two years, so treated as shelved."),
    ("none", ""), ("", ""), (None, ""), ("n/a -- operating line", ""), ("no_change", ""), ("Operating row. No page read reports a stoppage.",) * 2])
def test_quiet_period(rule, want):
    assert quiet_period(rule) == want
