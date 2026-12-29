# National and Local Media Network

## Scope

The media system adds a national broadcast directory and settlement-scaled local outlets. It reuses the canonical national settlement atlas through the existing healthcare settlement loader; it does not create a second geography or rename settlements.

## National channels

The catalogue contains 14 national radio channels and 15 national television channels. Each channel has a stable ID, Persian and English names, and a channel focus in both languages. Catalogue validation rejects duplicate IDs, incomplete records, and invalid channel types.

## Local coverage policy

A local outlet is derived on demand from the canonical settlement ID:

- Major cities: local radio and local television.
- Satellite cities: local radio and local television.
- Townships: community radio.
- Villages: a village radio bulletin relay.

Local stations are generated on demand, avoiding a huge duplicated station registry. The coverage summary reports one local radio service per mapped settlement and one local television service per major or satellite city.

## Text-first accessibility contract

The implementation produces plain text only. NVDA or another external screen reader owns speech output. The game does not synthesize speech, play audio, open media streams or require visual controls. Commands are keyboard-driven and output is linear and readable.

A later audio implementation may consume the same channel and programme data, but it must remain a separate optional presentation adapter.

## Schedules

National channels use the simulation's in-world time of day to select a descriptive programme slot. The schedule is catalogue data, not a claim that audio or video streams exist. The catalogue validator requires complete, non-overlapping coverage of all 1,440 minutes in a day. Times must use zero-padded 24-hour `HH:MM` format.

## Local news and event ingestion

Local bulletins do not invent breaking events. `MediaNetwork.record_simulation_event()` accepts records from a trusted simulation producer. Required fields are:

- `event_id`: stable identifier for the event.
- `settlement_id`: canonical settlement ID from the national atlas.
- `category`: one of `public_service`, `transport`, `health`, `emergency`, `culture`, `sport`, `economy`, `weather`, or `community`.
- `headline_fa` and `headline_en`: non-empty headlines in both supported languages.
- `occurred_at_minute`: non-negative integer from the simulation clock's absolute `elapsed_minutes` value.
- `verified`: must be the boolean value `True`, set by the trusted simulation producer.

News is filtered by the requested settlement and sorted by elapsed simulation time, so an event on the next in-world day is correctly newer than an event from the previous day. The bulletin displays the derived in-world day and `HH:MM` time. Re-ingesting an event ID updates its headline and time but cannot silently move it to another settlement.

The `verified` flag is an internal producer contract, not cryptographic authentication. Only trusted simulation systems should be allowed to call the ingestion method. The current adapter stores events in memory in the `MediaNetwork` instance; they are not persistent across process restarts. A shared event bus and durable event storage are future integration work, so this branch does not yet claim automatic news from other systems.

## CLI

- `media status`
- `media national`
- `media radio`
- `media television`
- `media local <settlement-id>`
- `media schedule <national-channel-id> [HH:MM]`
- `media news <settlement-id>`

The CLI normalizes unsupported language selections to Persian rather than passing an unsupported language into the media system.
