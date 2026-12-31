# Life in Paradise — Package 05: `visual_arts_fashion_creative/`

Pure Python stdlib simulation package covering **Visual Arts, Museums & Galleries, Art Market, Fashion & Apparel, Handicrafts, Creative Design & Architecture, and Culinary Arts** (Sections A–H). All artworks, auction houses, fashion brands, workshops, design firms, and recipes are strictly fictional / in-world.

## Highlights

- **Zero external dependencies**: Pure Python standard library (`Decimal`, `dataclasses`, `enum`, `json`, `unittest`).
- **Exact `Decimal` accounting**: Artwork valuations, auction fees, resale royalties, insurance premiums, museum/gallery tickets, apparel sales, ad contracts, raw materials, handicraft exports, design contracts, and restaurant P&L.
- **Schema & Delta Persistence**: `schema_version = 1` with `to_dict()`, `from_dict()`, `diff_from()`, and `from_delta()` recursive delta JSON save/load.
- **Bilingual Accessibility**: English (`en`, `dir="ltr"`) and Persian (`fa`, `dir="rtl"`) with structured `aria-live` (`polite` / `assertive`) metadata and a keyboard-first, text-first CLI compatible with NVDA / OS screen readers (no custom TTS engine forced).
- **Non-Visual Fashion Flow**: Player clothing design and shopping work completely via structured text descriptions (fabric, texture, color name, fit, care instructions, sizes, stock, price).
- **Sighted by Default**: `CharacterProfile.is_blind` and `ArtistProfile.is_blind` default to `False`.
- **Clean Sibling Adapters**:
  - `cultural_infrastructure/` (`CulturalInfrastructureAdapter`)
  - `architecture_interior_home/` (`ArchitectureInteriorAdapter`)
  - `global_trade_customs/` (`GlobalTradeCustomsAdapter`)

## Module Map

- `visual_arts_fashion_creative/models.py` — `SCHEMA_VERSION = 1`, `Decimal` helpers, `CharacterProfile` (`is_blind=False`), delta JSON diff/apply.
- `visual_arts_fashion_creative/i18n.py` — Bilingual `fa`/`en` catalog, `dir="rtl"`/`"ltr"`, `LiveAnnouncement` (`aria-live`).
- `visual_arts_fashion_creative/adapters.py` — Adapter hooks for `cultural_infrastructure/`, `architecture_interior_home/`, and `global_trade_customs/`.
- `visual_arts_fashion_creative/visual_arts.py` — **Section A**: 7 artist roles, styles, skill training, commissions, income, reputation, artworks.
- `visual_arts_fashion_creative/museums_galleries.py` — **Section B**: 7 museum types, 5 gallery types, guided tours, tickets, archives, opening events.
- `visual_arts_fashion_creative/art_market.py` — **Section C**: Auctions, `Decimal` valuation engine, NPC collectors, provenance, secondary resale, contracts, insurance.
- `visual_arts_fashion_creative/fashion.py` — **Section D**: Fictional houses/brands, seasonal collections, runway shows, NPC models/photographers, ad contracts, non-visual player design & shopping.
- `visual_arts_fashion_creative/handicrafts.py` — **Section E**: 8 crafts, workshops, raw materials, shop sales, custom orders, exhibitions, export adapter.
- `visual_arts_fashion_creative/creative_design.py` — **Section F**: 8 design disciplines, firms, commercial contracts, revenue, reputation, architecture/goods hooks.
- `visual_arts_fashion_creative/culinary_arts.py` — **Section G**: NPC chefs, culinary school, fictional recipes, competitions, food festivals, specialty restaurant P&L.
- `visual_arts_fashion_creative/state.py` — Unified `CreativeCivilizationState` persistence container.
- `visual_arts_fashion_creative/demo.py` — **Section H**: Runnable end-to-end active market demo.
- `visual_arts_fashion_creative/cli.py` — **Section H**: Keyboard-first NVDA-friendly bilingual CLI.
- `tests/test_visual_arts_fashion.py` — Unit and integration test suite.

## Quick Commands

```bash
python3 -m unittest discover -s tests -v
python3 -m visual_arts_fashion_creative.demo
python3 -m visual_arts_fashion_creative.cli
```
