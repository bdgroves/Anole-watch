"""Lizard records in full from GBIF, freely licensed lizard photos, buildings with heights (BD TOPO), names (OpenStreetMap)."""
import json, time, urllib.request, urllib.parse, os, collections
from concurrent.futures import ThreadPoolExecutor
def get(u, data=None, t=180, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={'User-Agent': 'map-data/1.0'}), timeout=t) as r: return r.read()
        except Exception as e: err = e; time.sleep(3 + 6 * k)
    print('  gave up', repr(err)[:140], u[:160], flush=True); return None
J = lambda u, **k: json.loads(get(u, **k) or b'null')
G = 'https://api.gbif.org/v1'
KEEP = ('key', 'scientificName', 'acceptedScientificName', 'verbatimScientificName', 'taxonKey', 'taxonRank', 'species', 'eventDate', 'year', 'basisOfRecord', 'datasetKey', 'institutionCode', 'collectionCode', 'catalogNumber', 'decimalLatitude', 'decimalLongitude', 'coordinateUncertaintyInMeters', 'locality', 'verbatimLocality', 'island', 'informationWithheld', 'dataGeneralizations', 'issues', 'georeferenceRemarks', 'recordedBy', 'occurrenceStatus', 'references', 'individualCount', 'elevation')
# 1. every anole over the archipelago, whatever name it is filed under
WKT = 'POLYGON((-61.95 15.75,-60.90 15.75,-60.90 16.60,-61.95 16.60,-61.95 15.75))'
keys = {}
for n, r in (('Anolis', 'GENUS'), ('Ctenonotus', 'GENUS'), ('Dactyloidae', 'FAMILY'), ('Anolidae', 'FAMILY')):
    m = J(f'{G}/species/match?name={n}&rank={r}&class=Reptilia'); print(n, {k: m.get(k) for k in ('usageKey', 'acceptedUsageKey', 'status', 'matchType', 'family')}, flush=True)
    if m.get('usageKey'): keys[n] = m['usageKey']
rec = {}
for n, k in keys.items():
    for extra in ('&hasCoordinate=true&geometry=' + urllib.parse.quote(WKT), '&hasCoordinate=false&country=GP'):
        off = 0
        while off < 20000:
            j = J(f'{G}/occurrence/search?taxonKey={k}{extra}&limit=300&offset={off}')
            if not j: break
            for q in j['results']:
                r = {a: q.get(a) for a in KEEP if q.get(a) not in (None, [], '')}
                r['media'] = [{a: m.get(a) for a in ('identifier', 'license', 'rightsHolder', 'creator', 'references')} for m in q.get('media', []) if m.get('type', 'StillImage') == 'StillImage']
                rec[q['key']] = r
            off += 300
            if j['endOfRecords']: break
        print(n, extra[:28], len(rec), flush=True)
ds = {}
for k in {r['datasetKey'] for r in rec.values()}: d = J(f'{G}/dataset/{k}') or {}; ds[k] = {'title': d.get('title'), 'doi': d.get('doi'), 'license': d.get('license')}
json.dump({'records': list(rec.values()), 'datasets': ds}, open('data/gbif-raw.json', 'w'), separators=(',', ':'))
print('records', len(rec), collections.Counter(r.get('species') for r in rec.values()).most_common(20))
# 2. photos anybody may reuse (CC0, CC BY, CC BY-SA)
ok, P = lambda l: any(s in (l or '').lower() for s in ('publicdomain', '/by/', '/by-sa/', 'cc0')), collections.defaultdict(list)
for r in rec.values():
    if r.get('decimalLatitude') is None: continue
    for m in r['media'][:3]:
        if ok(m['license']) and m['identifier']: P[r.get('verbatimScientificName') or r.get('scientificName')].append((r, m))
print('free photos', {k: len(v) for k, v in P.items()})
os.makedirs('data/photos', exist_ok=True); L = []
for sp, v in P.items():
    v.sort(key=lambda q: -(q[0].get('year') or 0))
    for n, (r, m) in enumerate(v[:60]): L.append((sp, n, r, m))
def ph(q):
    sp, n, r, m = q; u = m['identifier'].replace('/original.', '/medium.'); b = get(u, t=60, tries=2); f = f"{r['key']}-{n}.jpg"
    if b: open('data/photos/' + f, 'wb').write(b); return dict(file=f, name=sp, lon=r['decimalLongitude'], lat=r['decimalLatitude'], date=r.get('eventDate'), key=r['key'], **m)
with ThreadPoolExecutor(8) as ex: json.dump([x for x in ex.map(ph, L) if x], open('data/photos.json', 'w'), indent=0)
# 3. buildings with measured heights
BX = {'deshaies': (-61.812, 16.290, -61.766, 16.352), 'petiteterre': (-61.135, 16.159, -61.097, 16.187), 'saintes': (-61.682, 15.826, -61.552, 15.888), 'desirade': (-61.105, 16.285, -60.990, 16.345)}
for n, (w, s, e, nn) in BX.items():
    F = []
    for off in range(0, 40000, 5000):
        j = J(f'https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:batiment&SRSNAME=EPSG:4326&BBOX={w},{s},{e},{nn},urn:ogc:def:crs:OGC:1.3:CRS84&COUNT=5000&STARTINDEX={off}&OUTPUTFORMAT=application/json')
        if not j: break
        F += [dict(g=f['geometry'], h=f['properties'].get('hauteur'), n=f['properties'].get('nature'), u=f['properties'].get('usage_1')) for f in j['features']]
        if len(j['features']) < 5000: break
    json.dump(F, open(f'data/bati-{n}.json', 'w'), separators=(',', ':')); print('buildings', n, len(F), F[0] if F else None, flush=True)
# 4. names and outlines
Q = '[out:json][timeout:170];(nwr["name"]["natural"](15.77,-61.93,16.56,-60.94);nwr["place"~"island|islet"](15.77,-61.93,16.56,-60.94);nwr["name"]["amenity"~"place_of_worship|restaurant|bar|townhall"](16.295,-61.81,16.35,-61.77);nwr["man_made"="lighthouse"](15.77,-61.93,16.56,-60.94);way["name"]["natural"="beach"](16.29,-61.82,16.40,-61.70););out tags center;'
for host in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
    b = get(host, data=urllib.parse.urlencode({'data': Q}).encode(), tries=2)
    if b and b[:1] == b'{': open('data/osm.json', 'wb').write(b); print('osm', len(json.loads(b)['elements'])); break
print('DONE')
