# ROADMAP

Principle: no feature is implemented before its XML is verified by a differential export. Workflow: *JSON config → builder → XML → Editor import → FMF*.

## Phase 1 — Core workflow (DONE for Club properties)
- [x] Export/Import/FMF pipeline proven (E01–E06)
- [x] Club builder from JSON, round-trip test

## Phase 2 — Globe FC to a valid, playable state (next)
1. Stadium: create a Stadium (capacity 500), link to club (`Stadium` field on club page). Differential export.
2. League placement: add club to lowest Finnish division; determine whether this is a db_changes record (club's competition/division property) or edit of comps XML; verify with the editor's **Test Competitions** page.
3. Zero players/staff: import, save FMF, start a test career; observe whether squads are auto-generated (and which rule/flag controls it).
4. Currency check (€ vs £) in game.
5. Full-game test: new career with Globe FC, several seasons (youth intake, promotion/relegation, finances, calendar).

## Phase 3 — Rules for Globe FC only
- Inspect Advanced Rules (Rules menu in the editor) and registration rules for a per-club hook. Candidate hooks: squad registration rules per competition (applies to all clubs in that competition → would affect the whole Finnish division unless our club is alone in a custom competition — requires the user's consent), club contract/“not registered” flags.
- Fallback (likely needed): external Python validator reading FM CSV/HTML squad exports: one player per main nationality, ≥5 continents, academy unrestricted. Hard blocking inside the engine is **UNSUPPORTED until proven**.

## Phase 4 — Tower of Icarus architecture
- Only with a legitimately obtained copy; work on copies; read comps XML structure (Swiss, 8 divisions); test replacing a participant by changing team references; do not redistribute.

## Phase 5 — Generalisation
Existing-club edits, players/staff, partnerships, philosophy, registration rules, competitions — each gated on a verified experiment. Candidate extraction: build `schemas/*.json` per table from exports (Club done).
