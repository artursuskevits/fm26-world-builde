# CAPABILITIES (as of v1, 2026-11-30)

| Capability | Status | Evidence / note |
|---|---|---|
| Editor exports `db_changes` XML | VERIFIED | `samples/` |
| Editor imports XML (only with no pending changes) | VERIFIED | E06, E10 |
| XML → editor → FMF save | VERIFIED | `samples/globe_poc_v0.fmf`, `globe_poc_v1.fmf` |
| Property ids = 4CC ASCII; object uid = (random<<32)\|unique; base refs = id·(2³²+1); new-object refs = full uid | VERIFIED | E02, E04, E08 |
| JSON → XML generator, table schemas in `schemas/fm26_schema.json` | VERIFIED | `src/fm26wb/world.py`; 27/27 round trip |
| Club: names, year, reputation, nation, city, finances, infrastructure, stadium link | VERIFIED | E04, E08, E10 |
| Stadium creation (table 21: name, capacity, seating, city) | VERIFIED | E08 |
| Replace a team inside a competition (table 25, `ctms`, `lsop=0`) | VERIFIED (editor level) | E09 |
| Referential-integrity and ID-conflict validation | VERIFIED (unit tests) | `tests/test_world.py` (14 tests); base-DB conflicts only vs `known_ids.json` |
| Money: EUR→GBP conversion, monthly→weekly | VERIFIED rates in DB; in-game effect UNVERIFIED | E11 |
| Competition validity inside editor (Test Competitions run) | PARTIAL | ran w/o error; target group inactive (Stages 0), Globe standings not inspected |
| Editing existing clubs | HYPOTHESIS | same records with existing id and odvl |
| Players / staff creation | DOCUMENTED (FMME), not verified | |
| Zero staff / zero players start; auto-generated staff/players | UNKNOWN | needs the game |
| Free agents, calendar, youth intake, 1+ season, 2030 sim | PENDING | game tests deferred to a separate session |
| Per-club transfer / registration restrictions | UNKNOWN; likely UNSUPPORTED natively | Rules menu is nation/continent/international only (E12) |
| Athletic Bilbao / Chivas style mechanism | HYPOTHESIS | hard-coded/affiliation-based, not an editable property found |
| Nationality caps / ≥5 continents for one club | UNSUPPORTED (engine) — fallback external validator | not applied to any league |
| Advanced Rules / Swiss formats | DOCUMENTED existence; not examined | separate comps XML |

Licensing: FMME / Retro-FM-Workbench / football-manager-xml-converter have no license → no code reused.
| FMF container | VERIFIED encrypted; not decodable by us; editor is the only reader/writer | E14 |
| Rule vocabulary (squad size, foreign, home-grown, subs, registration, swiss) | DOCUMENTED (editor.exe strings) | docs/PHASE3_RULES_RECON.md |
| Rule editing via XML (export/diff/regenerate/import) | PENDING (GUI experiments E-rules) | hypothesis: `<list id="files">` in export carries changed comp XML |
| New cups/divisions/Swiss formats programmatically | PENDING / HYPOTHESIS | community reports Swiss 36-team feasible, playoffs hard |
| Tower of Icarus analysis | PENDING (file not obtained) | download needs login; not bypassed |
| Semantic diff / normalisation of editor exports | VERIFIED (32 tests) | `src/fm26wb/xmldiff.py` |
| Patch extraction + application to other exports | VERIFIED on 4 real experiments; retargeting uids PENDING | `docs/TOOLKIT.md` |
| Experiment catalog with regeneration check | VERIFIED | `experiments/` |
| FMF header structure / flag byte meaning | structure VERIFIED; flag meaning HYPOTHESIS | `docs/MODS_ANALYSIS.md` |
| Batch FMF→XML by command line | UNSUPPORTED (none found); GUI chain PENDING | `docs/BATCH_FMF_TO_XML.md` |
| Which mods carry competition changes | HYPOTHESIS from public text/names/flag; content not inspected | `docs/MODS_ANALYSIS.md` |
| Rules (basic Nation Rules `rule_group`, Advanced Rules `files`) present in XML export | VERIFIED | `docs/PHASE3_ADVANCED_RULES_FINDINGS.md` |
| Rules survive XML import→export and FMF save→load→export | VERIFIED (editor level) | a1==a2, a1~a3, a6~a7, a9~a10 |
| Programmatic change of one basic rule value, confirmed in editor | VERIFIED | day_of_month 30→29 (exp005) |
| Programmatic change of one registration rule (`max_squad_size` 68→67), confirmed via editor re-export | VERIFIED | exp007 |
| Registration rule vocabulary in XML (`squad_selection_rules`: type/compare_type/value) | VERIFIED structure; foreign-limit type names DOCUMENTED (strings), not yet exercised | PHASE3 docs |
| Modified Advanced Rules pass *Rules > Test Rules* / usable in game | PENDING | editor warns unverified rules are not usable in game |
| Tower of Icarus structure (Gibraltar, 8 divisions, ctms/Cdvi) | VERIFIED from export | exp008 |
| Per-club rules | still UNSUPPORTED/no evidence (rules attach to nation/competition groups) | |

## Phase 5 (v3, 2026-12-07)

| Capability | Status | Note |
|---|---|---|
| Audit / compare / conflict check of rule exports | VERIFIED (unit tests, D6 export) | static only |
| Registration, calendar, club modules selected by level/name | BUILT; editor import and Test Rules PENDING | `docs/PHASE5_BUILD_REPORT.md` |
| 20-season calendar check | VERIFIED as arithmetic | not an engine test |
| Winter break (`invalid_fixture_date_range`) | structure seen in Portugal export; in Estonia PENDING | H4 |
| Team add to competition (`ctms` lsop=0) generated by us | PENDING | seen in D6; H10 |
| Foreigner / nation home-grown rule types | DOCUMENTED (strings) only | H5 |
| U21 registration exemption, on-pitch foreigner limit, club colours, status, reserve/youth teams | UNSUPPORTED so far | H6–H9 |
| Economy payments | table only, nothing written | H12 |

## Home session 2026-12-07 (editor level only)

| Capability | Status | Note |
|---|---|---|
| Calendar B3.1 on D6: import + Test Rules | VERIFIED | 6/6; game engine PENDING |
| mikelinho 1-7 original, Test Rules | FAILED | II liiga B stage, 2 of 3 teams |
