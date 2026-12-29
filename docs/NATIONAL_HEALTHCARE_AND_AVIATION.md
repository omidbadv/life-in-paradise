# National Healthcare, Insurance and Aviation Network

## Scope and source of truth

This system extends the existing fictional national atlas. It does not create a second country map or duplicate settlements. The canonical source remains `data/world/atlas.json`, the 50 Pardis Province city shards, and the Paradise metropolitan-periphery registry.

The current mapped settlement hierarchy resolves to 16,870 settlements:
- 60 major cities;
- 2,060 satellite cities;
- 3,600 townships;
- 11,150 villages.

The 30 atlas islands receive separate island-health and air-access nodes. All coordinates remain fictional planning anchors. The generated network is a design inventory, not a claim that surveyed buildings, certified airfields, or live flight paths already exist.

## Healthcare

Every mapped settlement receives an appropriate first point of care:
- Major cities: general hospitals with emergency departments and specialty services.
- Satellite cities: 24/7 community health centres and urgent-care coordination.
- Townships: primary-care clinics, basic diagnostics, maternal/child care and telemedicine.
- Villages: rural health posts, vaccination, first aid, chronic-care follow-up and visiting clinicians.
- Islands: first-aid, telemedicine, coastal-rescue coordination and medical evacuation.

Major-city hospitals form the referral backbone. Local facilities are linked to the nearest major-city hospital using straight-line planning distance until the road router exposes reliable travel times. Paradise receives multiple tertiary/specialty centres rather than one implausibly oversized hospital.

The catalogue covers emergency medicine, trauma, cardiac and stroke care, oncology, paediatrics, maternity/neonatal care, surgery, intensive care, burns, infectious disease, renal care, mental health, rehabilitation, imaging, laboratory, blood bank, pharmacy and transplantation.

## National health insurance

Five policy families are defined:
1. Universal public basic.
2. Public plus.
3. Comprehensive health.
4. Employer group.
5. Visitor travel medical.

Claims calculate the insurer share, member share, network/out-of-network rate and remaining annual insurer limit. Emergency stabilisation does not require prior authorisation. Air-ambulance claims require medical necessity except where an immediate threat is represented by the emergency scenario. Policy state and annual usage belong in the future character/save model; this module calculates a claim without mutating a policy.

## Aviation and airlines

Every major city in the atlas receives an airport node. Paradise and Bandar-e Nilgun are international hubs; the configured Pardis Province gateway is a national/regional hub. Other major cities receive regional airports. Six fictional carriers cover national passenger services, regional routes, coastal/international services, cargo and island connections.

The first route graph uses a multi-hub-and-spoke pattern and deterministic frequency targets. All 30 islands receive helicopter/seaplane landing nodes and scheduled access corridors. Airport records include tower/flight-information, weather, rescue/fire, medical first response, cargo where appropriate, and accessible terminal wayfinding.

## Air ambulance and emergency coordination

Each major city receives an air-ambulance base. Every generated general or specialty hospital receives a helipad record. The fleet catalogue includes medical helicopters, utility helicopters, fixed-wing air ambulances and cargo aircraft for medical logistics. Night operations require an equipped base and weather clearance.

Emergency dispatch uses four triage levels. Critical cases, remote/island cases and long-distance urgent cases can trigger air-ambulance consideration. The receiving hospital must confirm specialty and capacity; dispatch must confirm a unit and weather. If flight is unavailable, the decision model falls back to ground response.

## Accessibility contract

All essential information must be available through concise text and screen-reader-compatible menus. No medical action may depend on a visual map, colour, animation, drag operation or spatial audio alone. Dispatch events must be readable in a persistent event log and optionally spoken. Terminals, hospital wayfinding, queue announcements, booking and patient handover require step-free and audible alternatives.

## Engineering boundaries and next integration stages

- Planning coordinates are not street-network distances.
- Flight corridors are not certified navigation procedures or live weather/ATC.
- Airport capacity and fleet counts are design assumptions, not operational forecasts.
- The next integration stage should connect these pure domain services to the world clock, population/NPC needs, jobs and economy, road routing, transit, save-state persistence, and bilingual keyboard-first command presentation.
