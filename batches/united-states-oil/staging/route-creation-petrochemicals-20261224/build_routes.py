"""Build staged route candidates for the new US petrochemical rows (discovery-petrochemicals-20261224).

Input: source_geometry/<slug>.geojson, the untouched source features picked for each row, with a "selection" block
that names the layer, the selection and the reason. Output: candidate_routes/new-<slug>.geojson, candidates.json,
staged_resolutions.json and worklist.json. No gap inside a mapped line is bridged. Rows with no map get a straight sketch between
sourced places (method endpoints_greatcircle), and a few partly mapped rows get one straight last piece, marked in the source feature.
Run: python build_routes.py   (needs shapely and pyproj)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import build_route_candidate as brc            # noqa: E402
import route_provenance                        # noqa: E402
import validate_route_candidate as gate        # noqa: E402
from adapter_base import geodesic_km, geom_endpoints  # noqa: E402
from route_integrity import load_boundaries, BOUNDARIES  # noqa: E402
from shapely.geometry import shape             # noqa: E402
from shapely.ops import unary_union            # noqa: E402
from pyproj import Geod                        # noqa: E402

DISCOVERY = HERE.parent / "discovery-petrochemicals-20261224"
MI = 1.609344
GEOD = Geod(ellps="WGS84")


def gaps_mi(parts):
    """Straight distances, in miles, between pieces that do not touch (nearest neighbor chain over the pieces)."""
    ls = [shape({"type": "LineString", "coordinates": p}) for p in parts]
    u = unary_union([l.buffer(0.0015) for l in ls])
    comps = [unary_union([l for l in ls if l.intersects(b)]) for b in (u.geoms if u.geom_type == "MultiPolygon" else [u])]
    comps = [c for c in comps if not c.is_empty]  # the union can leave a sliver that touches no piece
    from shapely.ops import nearest_points
    done, todo, out = [comps[0]], comps[1:], []
    while todo:
        best = min(((GEOD.inv(*(c for p in nearest_points(a, b) for c in (p.x, p.y)))[2] / 1609.344, i)
                    for a in done for i, b in enumerate(todo)), key=lambda t: t[0])
        out.append(round(best[0], 1)); done.append(todo.pop(best[1]))
    return sorted((g for g in out if g >= 0.3), reverse=True)


def main():
    if (HERE / "project_ids.json").exists():
        raise SystemExit("already appended: the routes are named by ProjectID now, see project_ids.json")
    cands = {c["slug"]: c for c in json.loads((DISCOVERY / "staged_new.json").read_text())["candidates"]}
    meta = {"mode": "route-creation", "commodity": "oil", "scope": {"country": "United States", "commodity": "oil"}}
    boundaries = load_boundaries() if BOUNDARIES.exists() else None
    units = []
    for src in sorted((HERE / "source_geometry").glob("*.geojson")):
        slug, fc = src.stem, json.loads(src.read_text())
        s, v, pid = fc["selection"], cands[src.stem]["values"], f"new:{src.stem}"
        if cands[slug]["class"] != "new_row":
            raise SystemExit(f"{slug} is not a new row")
        km = float(v["LengthKnown"]) * (MI if v["LengthKnownUnits"] == "mi" else 1) if v.get("LengthKnown") else None; want, unit = km and km / MI, "miles"
        method, countries = s.get("method", "gis_vector"), s.get("countries", ["united states"])
        sketched = sum(GEOD.line_length(*zip(*f["geometry"]["coordinates"])) / 1609.344 for f in fc["features"]
                       if (f.get("properties") or {}).get("note") == "straight sketch line, not a mapped route")
        parts = []
        for f in fc["features"]:
            g = f["geometry"]; cs = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            parts += [[p[:2] for p in c] for c in cs if len({tuple(p[:2]) for p in c}) > 1]  # a piece with one repeated point has no length
        geom = brc._normalize_geom({"type": "MultiLineString", "coordinates": parts})
        rel = f"candidate_routes/new-{slug}.geojson"; path = HERE / rel
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {
            "ProjectID": pid, "PipelineName": v["PipelineName"], "SegmentName": v.get("SegmentName") or "",
            "source": s["source"], "source_url": s["layer"], "source_saved": s["saved"]}, "geometry": geom}]}, indent=1))
        ep = geom_endpoints(geom)
        ends = {k: {"name": "", "lon": e[0] if e else None, "lat": e[1] if e else None} for k, e in zip(("start", "end"), ep)}
        qc = gate.validate_candidate(path, project_id=pid, commodity="oil", sheet_km=km and round(km, 1),
                                     allowed_countries=set(countries), method=method, replacement=False,
                                     boundaries=boundaries)
        named = [e for e in qc["errors"] if "[format] filename" in e]
        qc["errors"] = [e for e in qc["errors"] if e not in named]
        if named:
            qc["warnings"].append("[format] the file is named for the new row, not a ProjectID: the row has no ProjectID until it is appended")
        qc["passed"] = not qc["errors"]
        got, gaps = geodesic_km(geom) / MI, gaps_mi(parts)
        note = [s["what"], "", "Where to find it", f"- {s['source']}: {s['layer']}", f"- {s['selection']}", "",
                "How well it fits", (f"- The straight line measures" if method == "endpoints_greatcircle" else "- The line measures" if sketched else "- The mapped line measures")
                + f" about {got:,.0f} miles. " + (f"The new row says {want:,.0f} {unit}." if want else "The new row has no length.")]
        if sketched and method != "endpoints_greatcircle":
            note.append(f"- About {sketched:,.0f} of those miles are a straight sketch, not a mapped line.")
        if gaps:
            note.append(f"- The source leaves {len(gaps)} gap{'s' * (len(gaps) > 1)} in the line. The longest is about {gaps[0]} miles. The gaps are left open.")
        note += [f"- {x}" for x in s.get("fit", [])]
        note += ["- The drawn line is much shorter than the length on the row, so the automatic length check did not pass." if "length" in e and got < (want or 0) else "- The drawn line is much longer than the length on the row, so the automatic length check did not pass." if "length" in e else f"- A check did not pass: {e}." for e in qc["errors"]]
        if s.get("open"):
            note += ["", "What to check"] + [f"- {x}" for x in s["open"]]
        note = "\n".join(note)
        source = {"name": s["source"], "url": s["layer"], "license": s.get("license", ""), "odbl": bool(s.get("odbl")), "fetched_utc": s["saved"]}
        wl = {"project_id": pid, "sheet_rows": [], "pipeline_name": v["PipelineName"],
              "segment_names": [v["SegmentName"]] if v.get("SegmentName") else [], "commodity": "oil",
              "countries": countries, "sheet_length_km": km and round(km, 1), "current_route_accuracy": "no route",
              "current_route_notes": "", "current_route_creator": "", "current_route_ref": "",
              "existing_route": {"present": False, "geodesic_km": None}, "prior_suggestions": [], "gulfpub_hits": [], "facility_anchors": []}
        units.append(wl)
        refs = s["refs"]
        rec = brc._route_record(pid, "oil", {"traced": "traced", "endpoints_greatcircle": "endpoints"}.get(method, "gis"), geom, rel, source, s.get("georef"), False, {}, qc, ends, note, "", "", wl, "",
                                suggested_accuracy=s["accuracy"])
        rec["proposed_sheet"] = {"RouteCreator": "CB", "RouteNotes": s.get("route_notes", "CB: route from GIS source"), "Route [ref]": "; ".join(refs)}
        rec["proposed_refs"], rec["qc"] = refs, qc
        rec["provenance"] = route_provenance.summary(rec)
        cand = {"project_id": pid, "commodity": "oil", "sheet_rows": [], "pipeline_name": v["PipelineName"],
                "segment_names": wl["segment_names"], "countries": wl["countries"], "method": method, "geometry_file": rel,
                "source": source, "georef": s.get("georef"), "endpoints": ends, "length_km": rec["length_km"], "sheet_length_km": km and round(km, 1),
                "length_ratio": rec["length_ratio"], "current_route_accuracy": "no route", "suggested_route_accuracy": s["accuracy"],
                "replacement": False, "geometry_signals": {}, "qc": qc, "packet": "", "facility_anchors": [], "proposed_refs": refs,
                "proposed_sheet": rec["proposed_sheet"], "verifications": [], "tier": "", "researcher_notes": note}
        brc._upsert(HERE / "candidates.json", pid, cand, "candidates", meta)
        brc._upsert(HERE / "staged_resolutions.json", pid, rec, "resolutions", meta)
        print(f"{slug[:46]:46} {got:6.1f} vs {want or 0:6.1f} mi  {got / want if want else 0:4.2f} {s['accuracy']:7} {'PASS' if qc['passed'] else 'FAIL'} gaps {gaps[:4]} {'; '.join(qc['errors'])[:160]}")
    (HERE / "worklist.json").write_text(json.dumps({"meta": {**meta, "scope": {**meta["scope"], "rows": len(units), "project_ids": 0}}, "units": units}, indent=1))


if __name__ == "__main__":
    main()
