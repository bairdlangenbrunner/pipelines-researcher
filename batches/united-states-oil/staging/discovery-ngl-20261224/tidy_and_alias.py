#!/usr/bin/env python3
"""Small fixes to staged_new.json after the vetting merge, plus the Bluestem name staged on P2685.
Re-runnable: run after every merge_discovery_shards.py."""
import csv, json, re
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; SNAP = "GOIT_oil_ngl_snapshot_20261224.csv"
p = HERE / "staged_new.json"; d = json.loads(p.read_text(encoding="utf-8")); c = {x["slug"]: x for x in d["candidates"] if x.get("slug")}
ET10K = "https://www.sec.gov/Archives/edgar/data/1276187/000127618726000013/et-20251231.htm"
NS = "https://www.nsenergybusiness.com/projects/mariner-east-pipeline-system/"
OT = "https://www.offshore-technology.com/projects/mariner-east-project-pennsylvania/"
PGJ = "https://pgjonline.com/news/2022/february/mariner-east-pipeline-system-construction-complete-commissioning-in-progress"
POST = "https://www.post-gazette.com/powersource/policy-powersource/2018/02/08/DEP-fines-Mariner-East-pipeline-12-6-million-but-allows-work-to-resume-Sunoco/stories/201802080160"
FACT = "https://cms.energytransfer.com/wp-content/uploads/2019/06/2019_New_ME_Fact_Sheet_8.pdf"
EPDHIST = "https://enterpriseproducts.com/about-us/our-history/"

# Mariner East 2X: a page read after the vetting gives its own length and start town.
x = c["mariner-east-2x-ngl-pipeline"]; v, r = x["values"], x["refs"]
v.update({"LengthKnown": 402, "LengthKnownUnits": "km", "StartLocation": "Delmont", "StartState/Province": "Pennsylvania", "PipelineType": "transmission", "StartYear1": 2020, "StartMonth1": 12, "Capacity": "250000", "CapacityUnits": "bpd"})
r["Length [ref]"] = [NS]; r["StartLocation [ref]"] = [NS]; r["Start [ref]"] = [PGJ, NS]; r["Capacity [ref]"] = [OT, POST]
r["Diameter [ref]"] = list(dict.fromkeys(r["Diameter [ref]"] + [NS])); r["Construction [ref]"] = [PGJ, NS]
for u in (NS, OT):
    if u not in [q["url"] for q in x["verifications"]]: x["verifications"].append({"url": u, "ok": True, "contains_value": True, "name_found": True})
x["researcher_notes"] = f"""This proposes a new segment, Mariner East 2X, under the Mariner East 2 NGL Pipeline. It is a separate 16-inch pipe built beside the 20-inch Mariner East 2 (project P2452). It has no row of its own today.

Where to find it
- NS Energy project page, section "Mariner East 2X pipeline details": "a 16in-diameter parallel NGL pipeline, which runs for 402km from Delmont, Pennsylvania to the Marcus Hook Industrial Complex". {NS}
- Offshore Technology project page, facts box: "Mariner East 2X: 250,000bpd". {OT}
- Pittsburgh Post-Gazette, February 2018: "The second new pipeline will add 250,000 barrels per day". {POST}
- Pipeline & Gas Journal, February 2022: 16-inch pipe, partial service in the fourth quarter of 2020, construction complete in early 2022. {PGJ}
- Energy Transfer fact sheet, 2019, section "Mariner East 2X": it "parallels Mariner East 2" and is a "16-inch NGL pipeline". {FACT}

Length
- 402 km is about 250 miles. It starts in western Pennsylvania, so it is shorter than the 350 miles of Mariner East 2.
- The Post-Gazette called the two lines "twin, 350-mile-long pipelines" while they were being built. I used the figure that names this line.

Watch out
- Capacity: 250,000 barrels per day is the planned figure for this line. Energy Transfer's annual report for 2025 gives 380,000 for both lines together, so this figure plus the 275,000 on P2452 is more than the system moves. {ET10K}
- Start date: the December 2020 start covers the section from Delmont to Cornwall. NS Energy gives full service in the third quarter of 2021. Pipeline & Gas Journal says construction finished in early 2022.
- P2452 has a second start year of 2022, which may refer to this line.
- The $2.5 billion cost on P2452 covers the whole expansion, so cost is blank here.
- Opposition is marked yes for the Mariner East construction as a whole.

What I could not find
- An operating pressure, a proposal year, or a cost for this line alone."""

# West Texas Gateway: the owner cell was left out. The annual report supports the parent, as on the sheet's Lone Star rows.
x = c["west-texas-gateway-ngl-pipeline"]; x["values"]["Owner"] = "Energy Transfer LP [100.%]"; x["refs"]["Owner [ref]"] = [ET10K]
n = x["researcher_notes"].replace("- This is an inference and worth a check. The line was built", "- I entered Energy Transfer LP, as on the sheet's Lone Star rows. Its annual report for 2025 lists the line as its own: " + ET10K + "\n- The company that holds the line directly is probably Energy Transfer GC NGL Pipelines LP. The line was built")
x["researcher_notes"] = n.replace(" Owner was left out because its source could not be confirmed.", "")

# The two Kinetik lines are named the same way: one plain row each.
x = c["dewpoint-ngl-pipeline"]; x["values"].update({"PipelineName": "Dewpoint NGL Pipeline", "PipelineType": "transmission"}); x["values"].pop("SegmentName", None); x["name"] = "Dewpoint NGL Pipeline"
x["researcher_notes"] = x["researcher_notes"].replace(" It would sit under the name Kinetik NGL Pipeline System, with the segment name Dewpoint.", " It is one part of what Kinetik calls its Kinetik NGL Pipeline System.").replace(" If both are added, please decide whether they share the system name, with Brandywine as a second segment.", " Each has its own row under its own name.")

# Houston Ship Channel: one line of the group has a published size.
x = c["houston-ship-channel-ngl-pipeline"]
add = f"\n\nOne line's size\n- Enterprise's history page says it finished a \"16-inch pipeline from Mont Belvieu storage complex to Houston Ship Channel import/export terminal\" in 1991: {EPDHIST}\n- That is one line out of several, so I left diameter blank."
if EPDHIST not in x["researcher_notes"]: x["researcher_notes"] += add

c["sheridan-ngl-pipeline"]["values"]["CountriesOrAreas"] = "United States"
# End points joined by an en dash, as on the crude and products rows.
for s in ("eastman-mont-belvieu-longview-propane-ngl-pipeline", "hickory-bend-kensington-ngl-pipeline", "langley-siloam-ngl-pipeline", "majorsville-hopedale-ngl-pipeline",
          "majorsville-houston-ethane-ngl-pipeline", "sherwood-majorsville-ngl-pipeline", "stateline-sidney-ngl-pipeline"):
    v = c[s]["values"]
    for k in ("PipelineName", "SegmentName"):
        if v.get(k): v[k] = v[k].replace("-", "–")
    c[s]["name"] = v["PipelineName"]
# Long lines between plants, storage and markets: transmission, with the source that describes the line.
for x in c.values():
    if x["class"] == "new_row":
        if not x["values"].get("PipelineType"): x["values"]["PipelineType"] = "transmission"
        if not x["refs"].get("PipelineType [ref]"): x["refs"]["PipelineType [ref]"] = x["refs"]["Status [ref]"][:1]
# Sentences about this run's search limit say nothing about the pipeline.
LIMIT = re.compile(r"search limit|web search was not available|search budget", re.I)
for x in d["candidates"]:
    if not x.get("researcher_notes"): continue
    out = []
    for ln in x["researcher_notes"].split("\n"):
        if LIMIT.search(ln):
            b = "- " if ln.startswith("- ") else ""
            keep = [s for s in re.split(r"(?<=[.])\s+(?=[A-Za-z])", ln[len(b):]) if not LIMIT.search(s)]
            if not keep: continue
            ln = b + " ".join(keep)
        out.append(ln)
    x["researcher_notes"] = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()

# Bluestem: a shorter name for an existing row.
s, pid, name = "williams-conway-oklahoma-ngl-pipeline", "P2685", "Bluestem Pipeline"
m = c.get(s) or next(y for y in d["converted_to_alias"] if y["slug"] == s); assert m["matched_project_id"] == pid
rows = list(csv.reader(open(ROOT / "data" / SNAP, encoding="utf-8"))); h = rows[2]; g = lambda q, k: q[h.index(k)].strip()
i, q = next((i + 1, q) for i, q in enumerate(rows) if i > 2 and g(q, "ProjectID") == pid); assert not g(q, "OtherEnglishNames")
urls = m["refs"]["OtherEnglishNames [ref]"]
note = f"""I suggest adding another name to this row: Bluestem Pipeline.

Where the name appears
- Williams' own page for the line is titled Bluestem Pipeline: {urls[0]}
- World Pipelines, February 2019: "a 188 mile NGL pipeline, called the Bluestem Pipeline", from Conway, Kansas, to Kingfisher County, Oklahoma: {urls[1]}

What accepting does
- It fills the other English names cell and changes nothing else."""
rec = {"project_id": pid, "sheet_row": i, "pipeline_name": g(q, "PipelineName"), "segment_name": g(q, "SegmentName"), "wiki": g(q, "Wiki"), "ref_col": "",
       "value_cols": ["OtherEnglishNames"], "primary_value_col": "OtherEnglishNames", "values": {"OtherEnglishNames": name}, "primary_value": name, "current_ref": "",
       "class_in": "FILL", "class_out": "REFS_ADDED", "proposed_refs": urls, "verifications": [dict(w, name_found=True) for w in m["verifications"] if w["url"] in urls],
       "tier": "high", "independent": True, "source_language": "en", "researcher_notes": note, "alias_of_match": True}
assert len(rec["verifications"]) == 2, rec["verifications"]
d["candidates"] = [y for y in d["candidates"] if y.get("slug") != s]; d["converted_to_alias"] = [m]
cc = d["meta"].setdefault("class_counts", {}); cc.update({k: sum(y["class"] == k for y in d["candidates"]) for k in ("new_row", "monitor", "matched_existing")}); d["meta"]["n_candidates"] = len(d["candidates"])
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
(HERE / "staged_resolutions.json").write_text(json.dumps({"meta": {"commodity": "oil", "mode": "update", "qualifier": "alias-fills-from-matched-existing",
    "scope": {"csv": SNAP, "country": "United States", "include_pids": [pid]}, "n_fills": 1}, "resolutions": [rec]}, indent=1, ensure_ascii=False), encoding="utf-8")
print(cc)

# Notes written before the routes existed said "no route was drawn". Bring them in line with route-creation-ngl-20261224.
import json, re
from pathlib import Path
_here = Path(__file__).resolve().parent; _p = _here / "staged_new.json"; _d = json.loads(_p.read_text(encoding="utf-8"))
_drawn = {k["project_id"].split("new:")[-1] for k in json.loads((_here.parent / "route-creation-ngl-20261224" / "candidates.json").read_text(encoding="utf-8"))["candidates"]}
_GONE = re.compile(r"^(the |a |no )?((public )?route( map)?|map)?\s*((is|was|has been) )?(not )?(drawn|checked)?( here| yet)?\.$|^(no|the) (oil )?(route|map)s? .{0,40}drawn[^.]*\.$|^no (route|route map|public route map)[^.;,]*\.$|^i did not (draw a route|find a public map)[^.]*\.$|^not drawn\.$|^i found no public map of the (new )?line[^.]*\.$|^(a|a public) route map( that i (could )?check(ed)?| that could be traced)?\.$|^the route is not drawn\.$|^the texas railroad commission map could be used to draw one\.$|^this is a lead for drawing[^.]*\.$|^i saw no route map\.$", re.I)
_SWAP = [(", so I did not draw it", ""), (", diameter, pressure, a total construction cost, and a route map", ""), (" but I did not trace it", ""), (", but I did not trace it", ""),
         ("No construction year for the Ranger section, no cost and no public route map.", "No construction year for the Ranger section and no cost."),
         ("No capacity, diameter, pressure, start year or public route map.", "No capacity, diameter, pressure or start year."),
         ("No diameter, maximum operating pressure or public route map.", "No diameter or maximum operating pressure."),
         ("Pressure, start year, construction cost and a route map.", "Pressure, start year and construction cost."),
         ("Construction year, cost or a public route map.", "Construction year or cost."),
         ("Diameter, pressure, a total construction cost, and a route map.", "Diameter, pressure and a total construction cost."),
         (", and no route was drawn", ""), (" and did not find a public map of this line", ""), ("It does not show a route.", "")]
_TAIL = "\n\nRoute\n- A route is staged for this row. Its own card says where the line came from and how accurate it is."
_n = 0
for y in _d["candidates"]:
    if y["class"] != "new_row" or y["slug"] not in _drawn: continue
    out = []
    for ln in y["researcher_notes"].replace(_TAIL, "").split("\n"):
        for a, b in _SWAP: ln = ln.replace(a, b)
        bullet = "- " if ln.startswith("- ") else ""; body = ln[len(bullet):]
        keep = [s for s in re.split(r"(?<=[.])\s+(?=[A-Z])", body) if not _GONE.match(s.strip())]
        if body.strip() and not keep: continue
        out.append(bullet + " ".join(keep))
    bl = [b for b in re.split(r"\n\s*\n", "\n".join(out).strip()) if b.strip()]
    bl = [b for b in bl if not (len(b.split("\n")) == 1 and re.match(r"^(Route|Map|Route map|Length and route|What I could not find|Route and what I could not find)$", b.strip()))]
    new = "\n\n".join(bl) + _TAIL
    if new != y["researcher_notes"]: y["researcher_notes"] = new; _n += 1
_p.write_text(json.dumps(_d, indent=1, ensure_ascii=False), encoding="utf-8"); print("notes brought in line with the routes:", _n)
