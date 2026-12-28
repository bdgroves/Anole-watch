"""Larger copies of the chosen lizard photos, all CC BY."""
import json, urllib.request
P = {'marmoratus': '6273848399', 'ferreus': '5215713392', 'terraealtae': '5217106381', 'chrysops': '4153547584', 'marmoratus-palm': '6195399512'}
for n, k in P.items():
    r = json.loads(urllib.request.urlopen(f'https://api.gbif.org/v1/occurrence/{k}', timeout=60).read())
    for j, m in enumerate(r['media'][:3]):
        b = urllib.request.urlopen(m['identifier'].replace('/original.', '/large.'), timeout=60).read(); open(f'data/{n}-{j}.jpg', 'wb').write(b)
        print(n, j, len(b), m.get('license'), m.get('rightsHolder'), r.get('references'), r.get('eventDate'), r.get('verbatimLocality'), flush=True)
