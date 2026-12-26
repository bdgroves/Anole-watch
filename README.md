# 🦎 ANOLE-WATCH

**Six islands, six lizards, and one ice age.**

Guadeloupe plays the island of Saint Marie on *Death in Paradise*. In real life nearly every island there has its own anole lizard. This repo flies you to each one in 3D, then drains the sea to show which islands used to be the same island.

**🌐 [Fly the 3D map](https://brooksgroves.com/Anole-watch/)** · [flat map of every record](https://brooksgroves.com/Anole-watch/map.html) · 📝 [the story](https://brooksgroves.com/blog/six-islands-six-lizards.html)

## What's in the 3D map

- Laser-measured ground, forest and shallow seafloor (IGN LiDAR HD and RGE ALTI), with the French navy's bathymetry beyond
- Aerial photos at 20 cm, with sea colors from a cloud-free Sentinel-2 blend
- Real buildings at their measured heights in Deshaies, Les Saintes, La Désirade and Petite Terre
- Every anole on record, sorted by island and refreshed each Monday
- A sea-level slider, 0 to 125 meters down
- Six computer-sculpted lizards, colored from the 1964 field descriptions. They are not to scale.

## What happens when the sea drops

| Sea lower by | What joins |
|---|---|
| 9 m | Kahouanne and Basse-Terre |
| 21 m | La Désirade and Petite Terre |
| 23 m | The two main islands of Les Saintes |
| 27 m | La Désirade and Petite Terre with Guadeloupe |
| never in the ice ages | Marie-Galante and Les Saintes. They'd need more than 200 m |

Measured on Shom's 100 m seafloor grid, and on the 2 m laser survey for Kahouanne. The land has also moved a little since, so treat the depths and dates as "about."

## The lizards

| Lizard | Where |
|---|---|
| *Anolis marmoratus* | Basse-Terre and Grande-Terre |
| *Anolis kahouannensis* | Îlet à Kahouanne and Tête à l'Anglais |
| *Anolis terraealtae* | Les Saintes |
| *Anolis ferreus* | Marie-Galante |
| *Anolis chrysops* | Petite Terre |
| *Anolis desiradei* | La Désirade |

Six species, four or three? It depends who's counting: the Reptile Database (six), Thorpe et al. 2018 (four), or de Massary et al. 2021 (three, one per bank of seafloor).

## How the records are sorted

`src/fetch_occurrences.py` pulls every mapped record of the genus *Anolis* over the islands from GBIF each Monday and decides which lizard each record is from three things, in this order: a name that already says so, the island written on the label, and the island under the pin. Nothing is deleted. Doubtful spots get a flag and are drawn as hollow rings:

| Flag | Meaning |
|---|---|
| `stand-in` | Lines from France's national species list (TAXREF), all parked at 16.20 N, 61.54 W |
| `wrong-island` | Les Saintes and Petite Terre both have a Terre-de-Haut, and 15 museum specimens were swapped: 11 one way, 4 the other |
| `blurred` | The observer hid the exact spot on purpose |
| `rough` | Good to 10 km at best |

Records filed only as "Anolis," and those filed as anoles from other places, are left out.

## What's where

| | |
|---|---|
| `docs/` | The website. `index.html` is the 3D map, `map.html` the flat one |
| `docs/data/lizards.json` | The records, packed small for both maps |
| `docs/data/occurrences.geojson` | The same records as plain GeoJSON |
| `src/fetch_occurrences.py` | The Monday update |
| `map3d/` | How the 3D map was made: downloads, baking, sculpting the lizard, and the page's source |

```bash
pixi run fetch      # refresh the records
pixi run serve      # http://localhost:8000
```

To rebuild the 3D map: run the scripts in `map3d/fetch/` (they need open internet), then `seafloor.py`, `stitch.py`, `bake.py` and `extras.py` in `map3d/`, and `sh map3d/join.sh` to put the page together. Each script says how to call it at the top.

## Thanks

- Terrain, trees, buildings, photos: [IGN](https://geoservices.ign.fr/) (LiDAR HD, RGE ALTI, BD TOPO, BD ORTHO), Open Licence 2.0
- Seafloor: Shom, 2018, [MNT bathymétrique de façade de la Guadeloupe et de la Martinique](https://doi.org/10.17183/MNT_ANTS100m_HOMONIM_WGS84) (Homonim project)
- Sea color: contains modified Copernicus Sentinel data, 2021 to 2026
- Records: [GBIF](https://www.gbif.org/) and the museums and people behind it
- Places: © OpenStreetMap contributors
- Lizard photos: Wolfgang Ahlmer, Jean Meunier, Sylvain Montagner (iNaturalist, CC BY 4.0)
- Lizard descriptions: J. D. Lazell, [1964](https://doi.org/10.5281/zenodo.13522065)
- Drawn with [three.js](https://threejs.org/) (MIT)

A fan's map. Not connected with *Death in Paradise*, Red Planet Pictures or the BBC.
