# Advanced Rules Research Toolkit (Phase 3.1)

Pure Python (no GUI, no game, no process access). Works on editor XML exports only; never edits inputs in place.

| Piece | File | What it does |
|---|---|---|
| Model | `src/fm26wb/xmlmodel.py` | Parses an export into normalised records. Dropped/ignored: `db_random_id`, `version`, the editor's nested `id`, record order, enable markers (`real 0.0` + null odvl). Builds the *effective state* (last write wins; list operations kept as sequences). |
| Semantic diff | `src/fm26wb/xmldiff.py` | objects added/removed (create records), properties added/removed/changed (with 4CC names), list-operations added/removed. Text or JSON. |
| Patch | `xmldiff.make_patch / apply_patch` | Patch = records present in B but not A (multiset of normalised signatures). Apply appends them to a *copy* of any other export with fresh random ids, target's version and newline style; handles empty `db_changes`. |
| Catalog | `src/fm26wb/catalog.py`, `experiments/<id>/` | baseline.xml, modified.xml, diff.json/txt, patch.json, generated.xml, meta.json (`generated_equals_modified`). |
| CLI | `src/fm26wb/cli.py` | `diff`, `patch-make`, `patch-apply`, `catalog-add`, `catalog-verify`. |
| FMF facts | `src/fm26wb/fmf_header.py` | structural header facts only; no decoding. |
| Strings | `src/fm26wb/exe_strings.py` | static keyword extraction from binaries. |
| Tests | `tests/test_xmldiff.py` (18) + `tests/test_world.py` (14) | 32 tests on real editor exports; `py -3.14 -I -m unittest discover -s tests`. |

```powershell
py -3.14 -I src/fm26wb/cli.py diff samples/s04_stadium.xml samples/s05_swap.xml
py -3.14 -I src/fm26wb/cli.py patch-make samples/s04_stadium.xml samples/s05_swap.xml -o swap.json
py -3.14 -I src/fm26wb/cli.py patch-apply output/globe_fc_v1.xml swap.json -o output/with_swap.xml
py -3.14 -I src/fm26wb/cli.py catalog-add expNNN_name baseline.xml modified.xml --note "what changed"
py -3.14 -I src/fm26wb/cli.py catalog-verify
```
Seeded experiments: exp001 names, exp002 details, exp003 finance/infrastructure, exp004 competition team swap (all VERIFIED editor exports; regeneration from patch == modified).

Known limits: patches are record-level, so applying one twice duplicates list operations (tested, documented); a patch carries absolute `uid`s — retargeting to another object/competition needs an explicit remap step (not yet written); the diff cannot see competition XML unless the export carries it (PENDING experiment A).

## v3: Advanced Rules и модули Эстонии

| Файл | Назначение |
|---|---|
| `src/fm26wb/ruleset.py` | чтение любой выгрузки, выбор турниров селекторами |
| `src/fm26wb/checks.py` | ссылки, пирамида, число участников, дубли, конфликты модов |
| `src/fm26wb/inspect_rules.py` | `audit`, `compare`, `conflicts`, `diff` (включая Advanced Rules), `calendar` |
| `src/fm26wb/estonia/` | модули `registration`, `calendar`, `economy`, `club`; `build.py` |
| `scripts/home/`, `scripts/make_package.py` | домашние файловые операции и переносимый пакет |

Тестов в проекте: 63.
