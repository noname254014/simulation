# Data attribution

`hanoi_real.json` is derived from OpenStreetMap data: **© OpenStreetMap contributors**, available under the
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) — see <https://www.openstreetmap.org/copyright>.
The derived database is distributed under the same licence.

- Source: two Overpass API exports of central Hanoi (bbox 21.0215, 105.8425, 21.0435, 105.8655), OSM data of 2026-12-29.
- Built with: `python city_cli.py build --osm <export1.json> <export2.json> --bbox 21.0215,105.8425,21.0435,105.8655 --clip --assume-floors --compact --dt 1 --out hanoi_real.json`
- Changes made: clipped to the bbox; very short road links merged in the traffic graph (the street picture keeps them); lanes, speeds,
  capacities and many building heights filled from class tables or assumed (each building records its `height_source`).
- There is **no elevation data**: any terrain shown or simulated is an assumption of the model.

The other files in this folder (`city.json`, `index.json`, `replay_*.json`) are synthetic and do not contain OpenStreetMap data.
