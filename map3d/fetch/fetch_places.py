"""Buildings with heights (IGN BD TOPO) and place names (OpenStreetMap) for the 3D map."""
import json, time, urllib.request, urllib.parse
def get(u, data=None, t=60, tries=2):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={'User-Agent': 'map-data/1.0'}), timeout=t) as r: return r.read()
        except Exception as e: err = e; time.sleep(3)
    print('  gave up', repr(err)[:140], u[:200], flush=True); return None
BX = {'deshaies': (-61.812, 16.290, -61.766, 16.352), 'petiteterre': (-61.135, 16.159, -61.097, 16.187), 'saintes': (-61.682, 15.826, -61.552, 15.888), 'desirade': (-61.105, 16.285, -60.990, 16.345)}
for n, (w, s, e, nn) in BX.items():
    F = []
    for form in (f'{s},{w},{nn},{e},urn:ogc:def:crs:EPSG::4326', f'{w},{s},{e},{nn},EPSG:4326', f'{w},{s},{e},{nn}'):
        F = []
        for off in range(0, 30000, 3000):
            b = get(f'https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:batiment&SRSNAME=EPSG:4326&BBOX={form}&COUNT=3000&STARTINDEX={off}&OUTPUTFORMAT=application/json')
            j = json.loads(b) if b and b[:1] == b'{' else None
            if not j: break
            F += [dict(g=f['geometry'], h=f['properties'].get('hauteur'), n=f['properties'].get('nature'), u=f['properties'].get('usage_1')) for f in j['features']]
            if len(j['features']) < 3000: break
        print(n, form[-30:], len(F), str(F[0])[:200] if F else None, flush=True)
        if F: break
    json.dump(F, open(f'data/bati-{n}.json', 'w'), separators=(',', ':'))
Q = '[out:json][timeout:60];(nwr["name"]["amenity"~"place_of_worship|restaurant|bar|townhall|police"](16.295,-61.81,16.352,-61.77);way["name"]["natural"="beach"](16.29,-61.82,16.40,-61.70);nwr["man_made"="lighthouse"](15.77,-61.93,16.56,-60.94);way["place"~"island|islet"](15.77,-61.93,16.56,-60.94);way["building"](16.300,-61.800,16.312,-61.790););out tags center;'
for h in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
    b = get(h, urllib.parse.urlencode({'data': Q}).encode(), 90, 1)
    if b and b[:1] == b'{': open('data/osm.json', 'wb').write(b); print('osm', len(json.loads(b)['elements'])); break
print('DONE')
