# Life in Paradise — `persistent_world_social/`

Grand Autonomous World Expansion (**Chapter 10, Section 32** + **Chapter 17, Sections 48–49**) for `omidbadv/life-in-paradise`.

Pure Python standard library, zero external dependencies, `Decimal` economy catch-up, `schema_version = 1`, recursive delta JSON save/load, bilingual `fa`/`en`, `dir="rtl"` / `"ltr"`, `aria-live` (`polite` / `assertive`), and text-first NVDA-friendly CLI (sighted by default).

## Modules

1. **`persistent_world_social/i18n.py`**: Shared `SCHEMA_VERSION = 1`, bilingual `fa`/`en` selector, `dir="rtl"/"ltr"`, `aria-live` politeness normalization, `Decimal`-safe JSON serialization, and recursive `compute_delta` / `apply_delta` envelopes.
2. **`persistent_world_social/social_network.py` (Section 32)**: In-world social network with user accounts, character profiles, posts, comments, reactions, followers, business pages, public notices, social events (with RSVP), interest groups, private DMs, notifications, digital reputation, online-to-offline relationship impact, and anti-spam / anti-duplication guards (duplicate window, cooldown, rate limit, reputation penalty).
3. **`persistent_world_social/global_events.py` (Section 48)**: Central global event engine covering `regional`, `city`, `org`, `individual`, `family`, `economic`, and `environmental` scopes, prerequisites, consequences, priority queue, one-shot event guard, timed and condition-triggered events, multi-stage event chains, anti-loop protection (cycle detection, max chain depth, per-tick cap), and full event archive.
4. **`persistent_world_social/offline_catchup.py` (Section 49)**: Persistent offline world progression using `Decimal` arithmetic with concave logarithmic damping and hard caps (prevents runaway inflation/cash explosions even after 365+ days offline), compute budget cap (`max_compute_steps`, `max_elapsed_ms`), configurable activity levels (`off`, `minimal`, `normal`, `full`), pending global event dispatch, and bilingual away-summary report.
5. **`persistent_world_social/cli.py`**: Text-first NVDA-friendly CLI (`--lang en|fa`, `--screen-reader`, `--json`, `demo --days-away N --activity-level ...`).

## Quick Start

```cmd
python -m unittest discover -s tests -v
python -m persistent_world_social.cli demo --lang en --days-away 14 --activity-level normal
python -m persistent_world_social.cli demo --lang fa --screen-reader --days-away 30
```
