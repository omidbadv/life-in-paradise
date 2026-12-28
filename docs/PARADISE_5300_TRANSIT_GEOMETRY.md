# Paradise 5,300 km² Expansion Transit Geometry

The expansion transit layer extends the preserved 48-district citywide arterial graph
with 16 stable district hubs (districts 49-64) and 16 explicit access arterials.
The added hubs reuse the existing two-bank coordinate frame and connect to the
nearest preserved hub on the same bank. Existing hub IDs and road records are not
rewritten.

The 24 new services (12 Metrobus, 8 LRT and 4 monorail) now have:
- an ordered route through the integrated citywide road graph;
- a validated sequence of existing road-edge IDs and node IDs;
- 424 station records with coordinates projected onto their corridor edge;
- explicit station-to-street walking access in the multimodal graph;
- stop-to-stop passenger-service edges, mode, operating headway, speed, and
  recomputed running/cycle/fleet values using the selected corridor distance;
- accessibility metadata for step-free boarding, audible and tactile wayfinding,
  and screen-reader information.

Metrobus uses a dedicated busway aligned to primary arterials. LRT uses a
segregated low-floor rail reservation. Monorail uses an elevated automated
straddle-beam guideway. These are distinct infrastructure/service modes even
where the initial game-planning alignment shares an arterial corridor.

All coordinates and alignments are deterministic schematic game geometry.
They are connected and usable by the game's graph-based routing, but are not
surveyed construction alignments, final track engineering, or legal cadastre.
The 150 new neighborhood polygons, local street grids, parcel/address geometry,
and detailed 5,300 km² land/water boundary remain separate follow-on geometry
layers; the new transit does not claim those layers are already complete.
