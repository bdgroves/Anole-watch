#!/bin/sh
# puts the page's script together: engine + lizard cards + tour. Run from the repo root.
python3 - <<'P'
d = 'map3d/page/'
open('docs/app.js', 'w').write(open(d + 'engine.js').read().replace('//TOUR\n', open(d + 'facts.js').read() + open(d + 'tour.js').read()))
P
node --check docs/app.js && echo joined
