"""Every anole record over the Guadeloupe archipelago from GBIF, in full, plus photos anybody may reuse. For building the 3D map; the weekly job is fetch_occurrences.py."""
import json, os, time, collections, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
def get(u, t=40, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'map-data/1.0'}), timeout=t) as r: return r.read()
        except Exception as e: err = e; time.sleep(2 + 3 * k)
    print('  gave up', repr(err)[:120], u[:150], flush=True); return None
J = lambda u: json.loads(get(u) or b'null')
G = 'https://api.gbif.org/v1'; T0 = time.time()
KEEP = ('key', 'scientificName', 'acceptedScientificName', 'verbatimScientificName', 'taxonKey', 'taxonRank', 'species', 'eventDate', 'year', 'basisOfRecord', 'datasetKey', 'institutionCode', 'collectionCode', 'catalogNumber', 'decimalLatitude', 'decimalLongitude', 'coordinateUncertaintyInMeters', 'locality', 'verbatimLocality', 'island', 'informationWithheld', 'dataGeneralizations', 'issues', 'georeferenceRemarks', 'recordedBy', 'references')
WKT = urllib.parse.quote('POLYGON((-61.95 15.75,-60.90 15.75,-60.90 16.60,-61.95 16.60,-61.95 15.75))')
rec = {}
for n in ('Anolis',):
    m = J(f'{G}/species/match?name={n}&rank=GENUS&class=Reptilia'); assert m.get('rank') == 'GENUS', m; print(n, m.get('usageKey'), m.get('acceptedUsageKey'), m.get('status'), m.get('family'), flush=True)
    for x in ('&hasCoordinate=true&geometry=' + WKT, '&hasCoordinate=false&country=GP'):
        c = J(f'{G}/occurrence/search?taxonKey={m["usageKey"]}{x}&limit=0'); print('  ', x[:22], c and c['count'], flush=True)
        with ThreadPoolExecutor(4) as ex:
            for j in ex.map(lambda o: J(f'{G}/occurrence/search?taxonKey={m["usageKey"]}{x}&limit=300&offset={o}'), range(0, c['count'] + 1, 300)):
                for q in (j or {}).get('results', []):
                    r = {a: q.get(a) for a in KEEP if q.get(a) not in (None, [], '')}; r['media'] = [{a: m_.get(a) for a in ('identifier', 'license', 'rightsHolder', 'creator', 'references')} for m_ in q.get('media', []) if m_.get('type', 'StillImage') == 'StillImage']; rec[q['key']] = r
        print('   total', len(rec), round(time.time() - T0), 's', flush=True)
ds = {k: (lambda d: {'title': d.get('title'), 'doi': d.get('doi'), 'license': d.get('license')})(J(f'{G}/dataset/{k}') or {}) for k in {r['datasetKey'] for r in rec.values()}}
json.dump({'records': list(rec.values()), 'datasets': ds}, open('data/gbif-raw.json', 'w'), separators=(',', ':'))
print('records', len(rec), collections.Counter(r.get('species') for r in rec.values()).most_common(25), flush=True)
ok = lambda l: any(s in (l or '').lower() for s in ('publicdomain', '/by/', '/by-sa/', 'cc0')); L = []
print('photo licences', collections.Counter((m['license'] or '')[-40:] for r in rec.values() for m in r['media']).most_common(12))
for r in rec.values():
    if r.get('decimalLatitude') is not None: L += [(r, i, m) for i, m in enumerate(r['media'][:3]) if ok(m['license']) and m['identifier']]
print('free photos', len(L), flush=True); os.makedirs('data/photos', exist_ok=True)
def ph(q):
    r, i, m = q; b = get(m['identifier'].replace('/original.', '/medium.'), 25, 2); f = f"{r['key']}-{i}.jpg"
    if b: open('data/photos/' + f, 'wb').write(b); return dict(file=f, name=r.get('scientificName'), lon=r['decimalLongitude'], lat=r['decimalLatitude'], date=r.get('eventDate'), key=r['key'], **m)
with ThreadPoolExecutor(12) as ex: P = [x for x in ex.map(ph, L[:900]) if x]
json.dump(P, open('data/photos.json', 'w'), indent=0); print('saved', len(P), round(time.time() - T0), 's')
