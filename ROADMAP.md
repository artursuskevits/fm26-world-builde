# ROADMAP

Principle: nothing is implemented before a differential export proves its XML. Flow: JSON config → `world.py` (validate + build) → XML → Editor import → FMF.

## Done
- v0 (frozen, `versions/v0`): club-only generator, import + FMF + round trip.
- v1 (`versions/v1`): schema-driven tables (club, stadium), object references, competition team replacement, EUR→GBP money, validator, 14 unit tests.

## Next (needs game control or user decisions)
1. **Game test** (blocked: user denied `fm.exe` control). Provide an in-game checklist for the user or allow control: empty club start, auto-generated staff, free agents, calendar, finances (€ vs £, payroll field), youth intake nationalities, 1 season, up to 2030.
2. **Division choice**: confirm in New Game whether Finnish level-3/4 leagues can be loaded. If not, swap Globe FC into the First Division (level 2) via another `replace_team` op.
3. Staff/players: verify person table creation (FMME says `dcty` + table) only if the game shows a club needs staff; **do not fill the club without user consent**.
4. Existing-club editing experiment (odvl, current value), then generalise `known_ids` from exported base data.
5. Rules (Globe only): study nation-rules XML via *Rules > Add Nation Rules* on a throw-away copy; check whether registration rules can be keyed to a single club/competition. Applying anything league-wide needs explicit consent. Fallback: Python validator over FM CSV/HTML exports (one player per main nationality, ≥5 continents, academy exempt).
6. Tower of Icarus: only with a legitimately obtained copy, on copies; parse comps XML to learn Swiss/8-division structure.
7. Generator: add tables on demand (person, competition, partnership), keep `schemas/` as source of truth, add golden tests against each new sample.

## Phase 3 queue (see docs/PHASE3_RULES_RECON.md §5)
Run when the screen is free (editor foreground, fg.ps1 == editor): E14 baseline export with Finland converted to Advanced Rules → E15 squad size → E16 foreign limit → E17 subs → E18 home-grown → E19 new cup → E20 new division/Swiss. Every item: export, one change, export, diff, regenerate in `world.py` (new schema table/op), import, validate, unit test, log. Game tests stay PENDING until a separate session.

## Phase 3.1 done / next
Done: toolkit, catalog, tests, manual-experiment recipes, mod triage. Next (needs user clicks or a free screen): Experiment A (competition-only mod → export → diff) and B (one Advanced Rule). Then: write `schemas` entries for any new record types, add a uid-remap step to the patch engine, extend `world.py` to emit competition/rule records.

## Phase 5 (v3)
Сделано программно: универсальные разбор и проверки, модули Эстонии, статический календарь, домашний гайд, пакет.
Дальше: H1–H14 из `docs/HOME_TESTING_GUIDE.md` (редактор и игра дома); затем выбор базы, регистрации, выплат, клуба.
