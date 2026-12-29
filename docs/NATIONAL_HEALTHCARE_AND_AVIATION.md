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

Claims calculate the insurer share, member share, network/out-of-network rate, annual deductible and remaining annual insurer limit. Deductibles are applied before the coverage percentage. Emergency stabilisation and immediate-threat scenarios bypass prior authorisation; an air-ambulance claim also bypasses it when medical necessity has been confirmed. The calculator is deterministic and does not mutate a character policy or annual usage ledger.

## Aviation and airlines

Every major city in the atlas receives an airport node. Paradise and Bandar-e Nilgun are international hubs; the configured Pardis Province gateway is a national/regional hub. Other major cities receive regional airports. Six fictional carriers cover national passenger services, regional routes, coastal/international services, cargo and island connections.

The first route graph uses a multi-hub-and-spoke pattern and deterministic frequency targets. All 30 islands receive helicopter/seaplane landing nodes and scheduled access corridors. Airport records include tower/flight-information, weather, rescue/fire, medical first response, cargo where appropriate, and accessible terminal wayfinding.

## Air ambulance and emergency coordination

Each major city receives an air-ambulance base. Every generated general or specialty hospital receives a helipad record. The fleet catalogue includes medical helicopters, utility helicopters, fixed-wing air ambulances and cargo aircraft for medical logistics. Night operations require an equipped base and weather clearance.

Emergency dispatch uses four triage levels. Critical cases, remote/island cases and long-distance urgent cases can trigger air-ambulance consideration. The receiving hospital must confirm specialty and capacity; dispatch must confirm a unit and weather. If flight is unavailable, the decision model falls back to ground response.

## Game integration and keyboard commands

The `NationalServices` facade loads the healthcare, insurance and aviation networks together and keeps lookup indexes in memory for the running CLI session. The same facade exposes location lookup, local-care/referral lookup, insurance quotes and emergency response recommendations.

Available commands:
- `health status` — national coverage and service inventory.
- `health at <settlement-id>` — local facilities and planned referral hospitals.
- `insurance plans` — list the five policy families.
- `insurance quote <plan> <service> <amount> [out-of-network] [emergency] [immediate-threat] [medical-necessity]` — calculate insurer/member shares and authorisation state.
- `emergency <settlement-id> <minor|moderate|urgent|critical> [no-fly]` — recommend ground or air response and a receiving hospital.

Commands accept stable atlas IDs; exact settlement names are also accepted when unique. Ambiguous names are rejected rather than silently selecting the wrong location. Output is plain text, bilingual, keyboard-driven and screen-reader friendly.

## Accessibility contract

All essential information must be available through concise text and screen-reader-compatible menus. No medical action may depend on a visual map, colour, animation, drag operation or spatial audio alone. Dispatch events must be readable in a persistent event log and optionally spoken. Terminals, hospital wayfinding, queue announcements, booking and patient handover require step-free and audible alternatives.

## Engineering boundaries and next integration stages

- Planning coordinates are not street-network distances.
- Flight corridors are not certified navigation procedures or live weather/ATC.
- Airport capacity and fleet counts are design assumptions, not operational forecasts.
- The current CLI is a game-facing service entry point, not yet a character health record, persistent insurance ledger, staffed hospital simulation or live dispatch system.
- Next integration stages should connect these services to character health/injury states, NPC population needs, jobs and staffing, road routing, transit, save-state persistence, hospital capacity, pharmacy/laboratory workflows and bilingual audio events.


## Character-level clinical simulation

A persistent clinical layer now connects patient records to the national facility catalogue:
- Register player/NPC patient records with age, settlement, health score and insurance plan.
- Apply severity-based injuries and retain a medical history.
- Assign doctors, nurses and pharmacists; enforce daily appointment capacity and check-in.
- Admit and discharge patients while tracking occupied hospital beds.
- Dispense medicines from per-facility inventory and restock the formulary.
- Record primary-care visits and prescription claims against each patient's annual insurance ledger.
- Persist state in `saves/clinical_state.json`; local saves are excluded from version control.

Keyboard commands include `patient register/status/history`, `injury`, and `care appointment/checkin/visit/admit/discharge/prescribe`. These are fictional deterministic game mechanics, not medical advice or real-world clinical protocols. Staffing and pharmacy stock are simulation defaults.
