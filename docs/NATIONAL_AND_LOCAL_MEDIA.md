# National and Local Media Network

## Scope

The media system adds a national broadcast directory and settlement-scaled local outlets. It reuses the canonical national settlement atlas through the existing healthcare settlement loader; it does not create a second geography or rename settlements.

## National channels

The initial catalogue contains 14 national radio channels and 15 national television channels. Each channel has a stable ID, Persian and English display names, a subject focus and a media type.

## Local coverage policy

A local outlet is derived on demand from the canonical settlement ID:
- Major cities: local radio and local television.
- Satellite cities: local radio and local television.
- Townships: community radio.
- Villages: a village radio bulletin relay.

Local stations are generated on demand, avoiding a huge duplicated station registry. The initial coverage summary reports one local radio service per mapped settlement and one local television service per major or satellite city.

## Text-first accessibility contract

The current implementation produces plain text only. NVDA or another external screen reader owns speech output. The game does not synthesize speech, play audio, open media streams or require visual controls. Commands are keyboard-driven and output is kept linear and readable.

A later audio implementation may consume the same channel and programme data, but it must remain a separate optional presentation adapter.

## Schedules and news

National channels use a deterministic programme schedule based on the simulation's in-world time. The schedule is descriptive catalogue data, not a claim that audio/video streams exist.

Local news notices do not invent breaking events. They state when no verified simulation event is available. Event-driven bulletins can be added when the world event bus is integrated.

## CLI

- `media status`
- `media national`
- `media radio`
- `media television`
- `media local <settlement-id>`
- `media schedule <national-channel-id> [HH:MM]`
- `media news <settlement-id>`
