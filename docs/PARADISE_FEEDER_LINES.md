# Paradise district feeder-line system

## Network role

Feeder buses and accessible minibuses collect passengers at municipal-district mobility hubs and connect them to high-capacity transit interchanges. The passenger graph supports both directions, so a passenger can transfer from a feeder to metro, tram, BRT, commuter rail, Metrobus, LRT or monorail and return by the same feeder link.

## First connected layer

- 64 feeder services, one for each municipal district.
- Each service links its district mobility hub to the nearest high-capacity station on the same river bank where a same-bank station is available.
- Service IDs: FDR001-FDR064.
- Planning headways: 8 minutes peak, 12 minutes off-peak.
- Planning operating speed: 22 km/h.
- Vehicle planning class: low-floor 8-10 metre feeder bus or accessible minibus; nominal capacity 45 passengers.
- Fleet calculations include round-trip cycle time, terminal recovery and a 15% reserve.
- Passenger graph includes forward and reverse service edges.
- Accessibility metadata includes step-free boarding, wheelchair space, audible stop announcements, tactile stop identification and screen-reader timetables.

## Geometry and service boundary

Feeder links are connected in the multimodal passenger graph, but their direct hub-to-station lengths are schematic planning estimates (straight-line distance with a 1.30 street-circuity allowance). They are not surveyed road paths or live dispatch schedules. The current layer does not yet generate individual neighborhood curbside stops or detailed local feeder loops. Those require validated local street geometry and neighborhood access points. The 64 district links therefore establish a connected district-to-transit feeder backbone, not a claim that every front door has a feeder stop.

## Next expansion layers

1. Generate neighborhood-level feeder stops for the 200 municipal neighborhoods and snap each to validated local streets.
2. Add short-loop routes within dense neighborhoods, garden-city areas and new-township clusters.
3. Extend rural and satellite feeder services to township and village gateways, coordinated with regional bus and commuter rail.
4. Optimize transfer windows, accessibility dwell, fleet allocation and peak/off-peak schedules from demand matrices.
5. Replace schematic direct links with street-following route geometry and measured running times.
