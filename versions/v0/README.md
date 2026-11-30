# FM26 World Builder

Programmatic generation of Football Manager 26 Pre-Game Editor databases via the editor's own `db_changes` XML.

## Pipeline
`configs/*.json` → `src/fm26wb/builder.py` → `output/*.xml` → *Editor: File > Import* (needs no pending changes) → *File > Save Editor Data As* → `.fmf`.

## Use
```powershell
py -3.14 -I src/fm26wb/builder.py configs/globe_fc.json output/globe_fc_v0.xml
py -3.14 -I src/fm26wb/xml_inspect.py output/globe_fc_v0.xml
py -3.14 -I tests/compare_final_values.py output/globe_fc_v0.xml samples/r01_roundtrip.xml
```
Copy the XML into `Documents\Sports Interactive\Editor 26\editor data\` (or browse to it in the import dialog).

## Layout
`research/` raw research notes · `samples/` real editor exports + FMF · `schemas/` verified property tables · `configs/` editable JSON · `src/` code · `tests/` · `docs/` · `output/` generated XML.
See `RESEARCH_LOG.md` (experiments), `CAPABILITIES.md` (status table), `ROADMAP.md`.

## Status
Club creation incl. names, nation, city, founding year, reputation, finances and infrastructure is VERIFIED (import + round-trip). Stadium, league placement, rules and in-game tests are not done yet.
