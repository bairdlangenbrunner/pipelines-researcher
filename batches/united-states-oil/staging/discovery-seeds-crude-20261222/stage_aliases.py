#!/usr/bin/env python3
"""Turn the four oil matched_existing candidates into OtherEnglishNames fills.
Re-runnable: run after every merge_discovery_shards.py. Sources stay in the note; no ref cell is written."""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
S = ROOT / "batches/united-states-oil/staging/discovery-crude-20261222"
SNAP = "GOIT_oil_ngl_snapshot_20261222.csv"
A = {
 "maumee-lima-to-samaria-oil-pipeline": ("P0097", "Maumee Pipeline", "medium",
  "Another name for the Mid-Valley Oil Pipeline. A federal accident report from 2009 says the \"Maumee Pipeline System is a 994 mile long crude oil pipeline running from Longview, TX to Samaria, Michigan\", which is the Mid-Valley route. It also uses the name for the north end alone, from Lima, Ohio."),
 "navigator-panhandle-canyon-crossing-oil-pipeline": ("P7368", "NPHC Pipeline", "low",
  "Possible other name for the Western Fork of Glass Mountain. Navigator uses the name for its wider Panhandle network, so it may not fit this row alone. Please check before accepting."),
 "texstar-eagle-ford-oil-pipeline": ("P2656", "TexStar Crude Oil Pipeline", "medium",
  "Former name of the line NuStar bought from TexStar in December 2012. I matched it to the West Leg because the starting points are the same. No source says so in words, so there is a chance part of it belongs to the East Leg."),
 "tule-to-three-rivers-oil-pipeline": ("P6501", "Odem 8 Inch; Tule to Three Rivers", "medium",
  "The owner's own pages use these names for what looks like the same 8 inch line. The pages give two capacities and two directions, so there is a chance it is a second pipe."),
}
rows = list(csv.reader(open(ROOT / "data" / SNAP, encoding="utf-8")))
h = rows[2]; g = lambda r, c: r[h.index(c)].strip()
sheet = {g(r, "ProjectID"): (i + 1, r) for i, r in enumerate(rows) if i > 2 and g(r, "ProjectID")}
p = S / "staged_new.json"
d = json.loads(p.read_text(encoding="utf-8"))
done = {c["slug"]: c for c in d.get("converted_to_alias", [])}
done.update({c["slug"]: c for c in d["candidates"] if c["slug"] in A})
assert set(done) >= set(A), set(A) - set(done)
recs = []
for slug, (pid, name, tier, why) in A.items():
    c = done[slug]; n, r = sheet[pid]
    assert c["matched_project_id"] == pid
    assert not g(r, "OtherEnglishNames"), pid
    urls = c["refs"]["OtherEnglishNames [ref]"]
    note = f"I suggest adding another name to this row: {name}. {why}\n\nWhere the name appears\n" + "\n".join("- " + u for u in urls) + \
           "\n\nWhat accepting does\n- It fills the other English names cell and changes nothing else. The sources stay in this note."
    recs.append({"project_id": pid, "sheet_row": n, "pipeline_name": g(r, "PipelineName"), "segment_name": g(r, "SegmentName"),
        "wiki": g(r, "Wiki"), "ref_col": "", "value_cols": ["OtherEnglishNames"], "primary_value_col": "OtherEnglishNames",
        "values": {"OtherEnglishNames": name}, "primary_value": name, "current_ref": "", "class_in": "FILL", "class_out": "REFS_ADDED",
        "proposed_refs": urls, "verifications": [dict(v, name_found=True) for v in c["verifications"] if v["url"] in urls],
        "tier": tier, "independent": False, "source_language": "en", "researcher_notes": note, "alias_of_match": True})
d["candidates"] = [c for c in d["candidates"] if c["slug"] not in A]
d["converted_to_alias"] = [done[s] for s in A]
cc = d["meta"].setdefault("class_counts", {})
cc["matched_existing"] = sum(c["class"] == "matched_existing" for c in d["candidates"])
d["meta"]["n_candidates"] = len(d["candidates"])
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
(S / "staged_resolutions.json").write_text(json.dumps({"meta": {"commodity": "oil", "mode": "update", "qualifier": "alias-fills-from-matched-existing",
    "scope": {"csv": SNAP, "country": "United States", "include_pids": [r["project_id"] for r in recs]}, "n_fills": len(recs)},
    "resolutions": recs}, indent=1, ensure_ascii=False), encoding="utf-8")
print(len(recs), "alias fills;", len(d["candidates"]), "candidates left", cc)
