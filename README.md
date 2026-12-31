# Life in Paradise

**A Fully Accessible, Audio-Driven Life Simulation**  
*A Living World. An Endless Life.*

Life in Paradise is an ambitious, independent life-and-world simulation built with Python. The player experience is designed to be fully playable without sight: audio-first, keyboard-driven, and compatible with screen readers.

The world itself is not a world about blindness. People living inside it are sighted characters with ordinary, diverse lives. Accessibility belongs to the game's interface and presentation—not to the identity or limitations of the player's in-world character.

## Project principles

- **A living simulation:** systems interact instead of behaving like disconnected mini-games.
- **Audio as the primary interface:** meaningful sound, speech, spatial cues, and nonvisual feedback.
- **Keyboard-first interaction:** every essential action must be available without a mouse.
- **Screen-reader compatibility:** clear, predictable text output and accessible menus.
- **A coherent fictional world:** geography, history, culture, institutions, economy, and everyday life.
- **Bilingual foundation:** Persian and English are planned as supported game languages.
- **Independent identity:** this project is separate from Puerto Bravo.

## Current status

**Current package version: 0.2.0** — see [Release notes](docs/RELEASE_NOTES_0.2.0.md).


The repository is in its foundation and design phase. Paradise is now planned as a fictional two-bank megacity: 1,800 km2 of built-up urban area, a 5,300 km2 metropolitan region, a 17 million population target, 48 municipal districts, and a multimodal transit master plan. The existing 57.6 km2 central core remains the first detailed street-graph area; the wider city is not yet fully mapped or routable.

## Documentation

- [Vision and design principles](docs/VISION.md)
- [World bible](docs/WORLD_BIBLE.md)
- [Geographic atlas](docs/ATLAS.md)
- [Paradise metropolitan master plan — 48 districts, two shores](data/world/cities/paradise_metropolis_masterplan.json)
- [Pardis Province — 50 major cities, 2,000 satellite cities, 3,500 townships and 10,500 villages](data/world/provinces/pardis_province.json)
- [Pardis Province detailed master plan](docs/PARDIS_PROVINCE.md)
- [Pardis Province settlement catalogue — 50 independent city shards](data/world/provinces/pardis/)
- [Paradise metropolitan periphery — 60 satellite cities, 100 townships and 600 villages](data/world/cities/paradise_metropolitan_periphery.json)
- [Paradise periphery regional roads and transit network — 776 nodes, 828 road edges, 216 planned services](data/world/cities/paradise_periphery_network.json)
- [Detailed Paradise periphery design](docs/PARADISE_PERIPHERY.md)
- [Paradise periphery settlement facilities — complete services for 60 cities, 100 townships and 605 villages](docs/PARADISE_PERIPHERY_FACILITIES.md)
- [Paradise periphery detailed geometry — streets, intersections, blocks, parcels and building footprints for all 765 settlements](docs/PARADISE_PERIPHERY_GEOMETRY.md)
- [Paradise periphery road and transit corridor geometry — 828 road alignments and 216 route geometries within the approved 5,300 km2 region](docs/PARADISE_PERIPHERY_CORRIDORS.md)
- [Paradise integrated metropolitan routing — connected city-to-address graph for all 765 peripheral settlements](docs/PARADISE_INTEGRATED_METROPOLITAN_ROUTING.md)
- [Paradise integrated multimodal passenger routing — walk, metro, tram, BRT, bus, rail and vapur](docs/PARADISE_INTEGRATED_MULTIMODAL_ROUTING.md)
- [Paradise periphery growth reserves — streets, blocks, parcels, buildings and population capacity](docs/PARADISE_PERIPHERY_GROWTH_RESERVES.md)
- [Paradise metropolitan street backbone — 48 hubs, six crossings](data/world/cities/paradise_metropolitan_street_graph.json)
- [Paradise local streets and blocks — 11,040 blocks in 23 geographic shards](data/world/cities/paradise_metropolitan_local_streets.json)
- [Paradise public transport network — georeferenced routes and stations](data/world/cities/paradise_transit_network.json)
- [Paradise multimodal transport master plan](data/world/cities/paradise_transport_masterplan.json)
- [Paradise street graph data — 50 central neighbourhoods](data/world/cities/paradise_street_graph.json)
- [Paradise destinations — 1,000 legacy central places](data/world/cities/paradise_places.json)
- [Paradise facility-to-street access and schematic frontage routing](docs/FACILITY_BUILDING_ACCESS.md)
- [Paradise building and facility registry — 17,939 addressable records across 48 municipal districts](docs/PARADISE_BUILDING_REGISTRY.md)
- [Street-to-interior building visit bridge](docs/INDOOR_NAVIGATION.md#street-to-interior-visit-bridge)
- [Paradise capital facilities — 16,939 new facilities across 158 categories, preserving all 48 municipal districts and 50 central neighbourhoods](data/world/cities/paradise_capital_facilities.json)
- [Worldwide social venues and settlement rules](data/world/settlement_social_venues.json)
- [Paradise capital facilities design](docs/PARADISE_CAPITAL_FACILITIES.md)
- [Worldwide social venue design](docs/SETTLEMENT_SOCIAL_VENUES.md)
- [Paradise comprehensive transport master plan — roads, rail, metro, tram, BRT, buses, minibuses and charging](docs/PARADISE_COMPREHENSIVE_TRANSPORT.md)
- [National healthcare, health insurance, airlines, airports, medical aviation and persistent character care](docs/NATIONAL_HEALTHCARE_AND_AVIATION.md)
- [National healthcare and aviation policy data](data/world/national_healthcare_aviation.json)
- [National and local radio and television media network](docs/NATIONAL_AND_LOCAL_MEDIA.md)
- [National media channel catalogue](data/world/media_network.json)
- [Accessible indoor building navigation — sample layouts for home, hospital, mall and office](docs/INDOOR_NAVIGATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Audio and accessibility](docs/AUDIO_ACCESSIBILITY.md)
- [Development roadmap](docs/ROADMAP.md)

## Development

The project targets modern Python 3.11+ initially. Runtime dependencies will be kept minimal; optional audio backends will be isolated behind interfaces so the simulation can be tested without audio hardware.

No claim of production readiness is made at this stage. The architecture and content will evolve through small, testable milestones.

### National services in the game shell

The healthcare, insurance, airline and emergency systems are exposed through one game-facing service facade. In the CLI, use `health status`, `health at <settlement-id>`, `insurance plans`, `insurance quote <plan> <service> <amount>`, and `emergency <settlement-id> <triage-level>`. Add the optional flags shown by `help` for out-of-network claims and emergency air-ambulance authorisation exceptions. The interface is plain-text, bilingual, keyboard-first and screen-reader friendly. See [the national services design](docs/NATIONAL_HEALTHCARE_AND_AVIATION.md).

## Languages

- Persian (fa)
- English (en)

## License

No license has been selected yet. Until a license is added, all rights are reserved by the repository owner.

The Python world package provides a sharded local-street loader and a unified metropolitan street graph with mode-aware shortest-path routing. See `src/life_in_paradise/world/`.

The indoor-navigation package includes an accessible shortest-path engine and four illustrative sample floor layouts (home, hospital, shopping mall, and office). These are game-design examples rather than surveyed floor plans; they are loaded with `load_builtin_layout()` and support step-free and public-access route filters. See [Indoor Building Navigation](docs/INDOOR_NAVIGATION.md).

The multimodal network loader connects all 722 rail/BRT stations and 20 ferry piers to the walkable street graph, adds transfers between nearby stations, and models metro, tram, BRT, commuter rail, and vapur service edges.

Paradise has a dedicated citywide facilities layer with 16,939 additional destinations across all 48 municipal districts and 158 categories, preserving the original 1,000 central-core places (17,939 named destinations in total). See [Paradise Capital Facilities](docs/PARADISE_CAPITAL_FACILITIES.md).

A world-wide social venue layer ensures coffeehouses, bars/pubs, casinos, mosques and churches in every city and satellite city, with scaled community venues in townships and villages. See [Settlement Social Venues](docs/SETTLEMENT_SOCIAL_VENUES.md).

The capital facilities catalogue defines 16,939 additional facilities across 158 categories (17,939 named destinations including the preserved 1,000-place core). The national settlement hierarchy contains 16,870 settlements across five classes.

Paradise's integrated transport plan preserves the 48 districts and all existing rail stations, while adding 300 city-bus routes, 8 regional commuter-rail corridors, 36 electric-bus services, 48 local minibus routes and named access points for every suburban settlement. See [Comprehensive Transport](docs/PARADISE_COMPREHENSIVE_TRANSPORT.md).

The detailed transport-operations layer assigns all 2,600 city bus stops to existing street segments, computes ordered stop-to-stop street routes, and derives service headways and peak fleet requirements for 666 public-transport lines. See [Detailed Transport Operations](docs/PARADISE_DETAILED_TRANSPORT_OPERATIONS.md).

The periphery facilities layer generates a named civic, health, education, commerce, safety, utility, green-space and mobility inventory for all 765 Paradise-linked settlements (60 satellite cities, 100 townships, 600 new villages and five preserved legacy villages). See [Periphery Settlement Facilities](docs/PARADISE_PERIPHERY_FACILITIES.md).

The periphery geometry layer generates connected local street grids, numbered parcels, building footprints and street-addressed facility sites for all 60 satellite cities, 100 townships, 600 new villages and five preserved legacy villages. Compact detailed cores are non-overlapping; the remainder of each approved built-up footprint stays reserved for later growth mapping. See [Periphery Detailed Geometry](docs/PARADISE_PERIPHERY_GEOMETRY.md).

The periphery corridor layer converts all 828 regional road links and 216 transit services into named, continuous, game-routable geometries while preserving the 5,300 km2 metropolitan area and accounting for right-of-way inside the approved infrastructure reserve. See [Paradise Periphery Corridors](docs/PARADISE_PERIPHERY_CORRIDORS.md).

The integrated metropolitan-routing loader reuses the capital street graph, attaches all 828 regional corridors, joins 765 settlement access gates to local grids, and exposes routeable building, parcel and facility addresses. The generated road graph is validated as one connected component from the capital into the periphery. See [Integrated Metropolitan Routing](docs/PARADISE_INTEGRATED_METROPOLITAN_ROUTING.md).

Paradise's multimodal passenger router joins the integrated capital-to-address road graph with 722 high-capacity stations, 2,600 city-bus stops, regional services and 20 vapur piers. It calculates walking access, planned in-vehicle running time, expected half-headway waiting and transfers for address-to-address journeys. See [Paradise Integrated Multimodal Routing](docs/PARADISE_INTEGRATED_MULTIMODAL_ROUTING.md).


### National and local media

The text-first media directory provides national radio and television channels, settlement-scaled local outlets and simulation-time programme schedules. Use `media status`, `media national`, `media radio`, `media television`, `media local <settlement-id>`, `media schedule <channel-id> [HH:MM]`, and `media news <settlement-id>`. All output is plain text for NVDA or another external screen reader; the game currently does not synthesize speech or play broadcast audio.

### Paradise 5,300 km² expansion

- [Paradise 5,300 km² main-city expansion target and enlarged satellite settlements](docs/PARADISE_5300_EXPANSION.md)
- [Paradise expansion target data](data/world/cities/paradise_5300_expansion_plan.json)
- [توسعهٔ حمل‌ونقل و زندگی اجتماعی پردیس در مقیاس ۵٬۳۰۰ کیلومتر مربع](docs/PARADISE_5300_TRANSPORT_AND_COMMUNITY.md)
- [دادهٔ افزایشی حمل‌ونقل و خدمات اجتماعی پردیس](data/world/cities/paradise_5300_city_services_expansion.json)
