"""Every anole on record in Guadeloupe, from GBIF, sorted by island.

Writes two files:
  docs/data/occurrences.geojson   for the flat map (map.html)
  docs/data/lizards.json          the same records, packed small, for the 3D map

Names are messy: until recently most of these lizards were all filed as Anolis marmoratus.
So each record gets its lizard from three things, in this order:
  1. a name that already says so (terraealtae, or the old "marmoratus chrysops", and so on)
  2. the island written on the label
  3. the island the pin is on
Nothing is deleted. Records with a doubtful pin are flagged so the maps can show them hollow.

  python src/fetch_occurrences.py               fetch and write
  python src/fetch_occurrences.py --from x.json  use a saved download instead
"""
from __future__ import annotations

import collections
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

GBIF = "https://api.gbif.org/v1"
DATA = Path(__file__).resolve().parents[1] / "docs" / "data"
BOX = "POLYGON((-61.95 15.75,-60.90 15.75,-60.90 16.60,-61.95 16.60,-61.95 15.75))"

SPECIES = ["marmoratus", "kahouannensis", "terraealtae", "ferreus", "chrysops", "desiradei"]  # order matters: the 3D map reads positions
# Boxes drawn through open water, so each one holds a whole island and no other (west, south, east, north)
ISLANDS = {
    "kahouannensis": [(-61.795, 16.355, -61.768, 16.375), (-61.769, 16.377, -61.760, 16.386)],  # Kahouanne; Tete a l'Anglais
    "terraealtae": [(-61.70, 15.80, -61.50, 15.905)],    # Les Saintes
    "ferreus": [(-61.36, 15.85, -61.17, 16.03)],         # Marie-Galante
    "chrysops": [(-61.15, 16.14, -61.08, 16.20)],        # Petite Terre
    "desiradei": [(-61.11, 16.28, -60.95, 16.37)],       # La Desirade
}
# What a label says when it means one of the small islands. "Terre-de-Haut" alone is no help: Les Saintes and Petite Terre
# both have one. "La Desirade" alone isn't either: Petite Terre belongs to that commune.
LABELS = [("chrysops", r"petite[ -]terre"), ("terraealtae", r"\b(les|îles? des|iles? des) saintes\b"),
          ("ferreus", r"marie[ -]?galante"), ("kahouannensis", r"kahouann?e")]
NAMES = {"kahouannensis": "kahouannensis", "chrysops": "chrysops", "desiradei": "desiradei", "terraealtae": "terraealtae",
         "terrae-altae": "terraealtae", "caryae": "terraealtae", "ferreus": "ferreus"}
MAIN = ("marmoratus", "speciosus", "inornatus", "girafus", "setosus", "alliaceus")
QA = {0: None, 1: "stand-in", 2: "wrong-island", 3: "blurred", 4: "rough"}
KIND = {"HUMAN_OBSERVATION": "H", "PRESERVED_SPECIMEN": "P", "MACHINE_OBSERVATION": "M", "OCCURRENCE": "O",
        "MATERIAL_CITATION": "C", "MATERIAL_SAMPLE": "S"}


def island(lon: float, lat: float) -> str:
    for name, boxes in ISLANDS.items():
        if any(w <= lon <= e and s <= lat <= n for w, s, e, n in boxes):
            return name
    return "marmoratus"


def named(sci: str) -> str | None:
    """The lizard this name means, 'marmoratus' for the catch-all, None for anything that isn't one of the six."""
    s = sci.lower()
    if " x " in s and "desiradei" in s:
        return "marmoratus"                              # a cross; leave it with the catch-all
    for word, sp in NAMES.items():
        if word in s:
            return sp
    return "marmoratus" if any(w in s for w in MAIN) else None


def label(rec: dict) -> str | None:
    text = f"{rec.get('locality') or ''} {rec.get('verbatimLocality') or ''}".lower()
    for sp, words in LABELS:
        if re.search(words, text):
            return sp
    return None


def sort_out(rec: dict) -> tuple[str, int] | None:
    name = named(rec.get("scientificName") or "")
    if name is None:
        return None
    lon, lat, rough = rec["decimalLongitude"], rec["decimalLatitude"], rec.get("coordinateUncertaintyInMeters") or 0
    here, said = island(lon, lat), label(rec)
    blurred = "at the request" in (rec.get("informationWithheld") or "") or "floutage" in (rec.get("informationWithheld") or "")
    standin = abs(lat - 16.198) < 0.006 and abs(lon + 61.540) < 0.006
    sp = name if name != "marmoratus" else said or (here if not (blurred or standin or rough >= 10000) else name)
    if standin:
        return sp, 1
    if blurred:
        return sp, 3
    if here != sp:
        return sp, 2
    return sp, 4 if rough >= 10000 else 0


def fetch() -> list[dict]:
    import requests

    def get(path, **q):
        for k in range(5):
            try:
                r = requests.get(f"{GBIF}/{path}", params=q, timeout=90)
                r.raise_for_status()
                return r.json()
            except Exception as e:  # noqa: BLE001
                err = e
                time.sleep(3 + 5 * k)
        raise err

    m = get("species/match", name="Anolis", rank="GENUS", **{"class": "Reptilia"})
    assert m.get("rank") == "GENUS" and m.get("genus") == "Anolis", m
    out, offset = {}, 0
    while True:
        j = get("occurrence/search", taxonKey=m["usageKey"], geometry=BOX, hasCoordinate="true", limit=300, offset=offset)
        for r in j["results"]:
            out[r["key"]] = r
        offset += 300
        if j.get("endOfRecords", True):
            return list(out.values())
        time.sleep(0.3)


def main() -> None:
    if "--from" in sys.argv:
        recs = [r for r in json.loads(Path(sys.argv[sys.argv.index("--from") + 1]).read_text())["records"] if r.get("decimalLatitude") is not None]
    else:
        recs = fetch()
    rows, feats, names, left = [], [], {}, 0
    for r in sorted(recs, key=lambda r: r["key"]):
        got = sort_out(r)
        if got is None:
            left += 1
            continue
        sp, qa = got
        sci = re.sub(r"\s+\(?[A-ZÉ][\w&.,é\- ]*\d{4}\)?$", "", r.get("scientificName") or "")   # drop the author and year
        lon, lat = round(r["decimalLongitude"], 5), round(r["decimalLatitude"], 5)
        gid = str(r.get("gbifID") or r["key"])
        rows.append([lon, lat, SPECIES.index(sp), qa, r.get("year") or 0, KIND.get(r.get("basisOfRecord"), "O"), names.setdefault(sci, len(names)), int(gid)])
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": {
            "taxon": f"Anolis {sp}", "scientificName": sci, "date": (r.get("eventDate") or "")[:10] or None, "basis": r.get("basisOfRecord"),
            "dataset": r.get("institutionCode"), "gbifID": gid, "qa": QA[qa]}})
    if len(rows) < 2500:
        sys.exit(f"only {len(rows)} records came back; keeping last week's files")
    n = collections.Counter(SPECIES[x[2]] for x in rows)
    flags = collections.Counter(QA[x[3]] for x in rows if x[3])
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "lizards.json").write_text(json.dumps({"updated": now, "left": left, "n": n, "flags": flags, "names": list(names), "r": rows}, separators=(",", ":"), ensure_ascii=False))
    (DATA / "occurrences.geojson").write_text(json.dumps({"type": "FeatureCollection", "metadata": {"source": "GBIF", "updated": now, "flagged": flags}, "features": feats}, separators=(",", ":"), ensure_ascii=False))
    print(len(rows), "records", dict(n), "flagged", dict(flags), "left out", left)


if __name__ == "__main__":
    main()
