# FM26 World Builder

Programmatic generation of Football Manager 26 Pre-Game Editor databases via the editor's own `db_changes` XML.

## Pipeline
`configs/*.json` → `src/fm26wb/builder.py` → `output/*.xml` → *Editor: File > Import* (needs no pending changes) → *File > Save Editor Data As* → `.fmf`.

## Use (v1)
```powershell
py -3.14 -I src/fm26wb/world.py configs/globe_fc_v1.json output/globe_fc_v1.xml   # validates, then builds
py -3.14 -I -m unittest discover -s tests -v                                       # 14 tests
py -3.14 -I src/fm26wb/xml_inspect.py output/globe_fc_v1.xml                       # decode records
```
`builder.py` / `configs/globe_fc.json` are the v0 generator (kept for history; frozen copy in `versions/v0`).
Copy the XML into `Documents\Sports Interactive\Editor 26\editor data\` (or browse to it in the import dialog).

## Layout
`research/` raw research notes · `samples/` real editor exports + FMF · `schemas/` verified property tables · `configs/` editable JSON · `src/` code · `tests/` · `docs/` · `output/` generated XML.
See `RESEARCH_LOG.md` (experiments), `CAPABILITIES.md` (status table), `ROADMAP.md`.

## Phase 5 (Estonia)
At home start with `docs/HOME_TESTING_GUIDE.md`. Package: `py -3 -I scripts/make_package.py`.

## Status
Club creation incl. names, nation, city, founding year, reputation, finances and infrastructure is VERIFIED (import + round-trip). Stadium, league placement, rules and in-game tests are not done yet.
