# RESEARCH_LOG — FM26 World Builder

Labels: **VERIFIED** (experiment), **DOCUMENTED** (docs/source), **HYPOTHESIS**, **UNSUPPORTED**.
Date of session: 2026-11-30. Editor: Steam app 3551390 "Football Manager 26 Pre-Game Editor", buildid 23241532.

## Environment (VERIFIED)
- Editor install: `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 26 Editor\` (editor.exe, `data\*.fmf`, `shared\data\...`).
- Two databases ship with the editor: `db\2600` (FM26 base, v26.0.0, 24/11/2025) and `db\2620` (official update v26.2.0, 13/03/2026, requires 26.1.0). Their descriptor is a plain XML next to the `.dat` files (`2600_fm.xml`). Data files (`*.dat`, `*.dbc`, `*.fmf`) are binary/compressed — not readable, and we do not modify them.
- `.edt` files in `db\*\edt\permanent` are **UTF-16 text scripts** (some with BOM, some without) with commands such as `"TRANSFER_EMBARGO" "Club" "start" "end" "appeal"`, `"FORCE_STADIUM_TEMPLATE"`, `"STARTING_SUPPORT_STAFF"`, `"SUGAR_DADDY"`, `"BAN"/"DONT_REGISTER"`. A second, older text-based change language exists (DOCUMENTED by reading these files; not used by us).
- User data: `Documents\Sports Interactive\Editor 26\` (editor data, languages, skins) and `Documents\Sports Interactive\Football Manager 26\editor data\` (where the **game** looks for `.fmf` editor-data files; also holds workshop items).
- `editor.exe` string table (read-only static `strings`-style scan, DOCUMENTED): mentions `db_changes`, `xml_file_to_replace`, `comp_xml`, `swiss_system`, `import_squad_registration_date_ranges`, `import_relegation_rules`, `import_qualification_rules`, `import_registered_teams`, `compress_xml_files`, `encrypt_xml_files`, "Advanced Rules Field", "Select a 'sicomps' folder containing comps.dbc", "No space is allowed in the comp xml filename". So competitions are described by **XML files stored inside comps.dbc / FMF**, separate from `db_changes`.

## Third-party projects (DOCUMENTED; nothing downloaded or executed) — see `research/repos_research.md`
- FMME (AlessandroCarcangiu): best FM26 source; no license (all rights reserved → we re-derived everything experimentally instead of copying code).
- Retro-FM-Workbench: skeleton only, conflicting table ids; not used.
- football-manager-xml-converter: FM21–FM24 only; useful for the 4CC / uid hypothesis, which we then VERIFIED on FM26.
- Tower of Icarus (FMScout, BLITZ NIMROD): page content is mostly images; Swiss format, 8 divisions, Advanced Rules usage, install file types are **not publicly documented** on the page. See `research/tower_of_icarus_research.md`. Not downloaded.

## Experiments
### E00 Editor launch / GUI automation notes (VERIFIED)
- Launching via Steam URI failed from the automation tool; editor.exe was already running. Its window was minimized; restored with Win32 `ShowWindow`, repositioned with `MoveWindow` (`src/gui_tools/movewin.ps1`). No memory access / injection.
- A large dark rectangle over the screen was the user's Task Manager window (masked by the tool). Left untouched; the editor was moved away from it.
- At first contact the editor already contained one pending blank Club (unique id 2000778245) — leftover session state (`unsaved_database_changes.tmp`).

### E01 Export XML exists (VERIFIED)
`File > Export` writes `<name>.xml`. The `File > Import` item is **disabled while there are pending database changes** and enabled after `Database Changes > Clear`. `File > Merge Editor Data (Database Changes Only)` only lists FMF items, not XML. Import accepts "dbc or xml editor file".
Dialog quirk: the export/import dialog browses a folder tree; last-used folder changes between `Editor 26\editor data` and `Football Manager 26\editor data`.

### E02 Baseline blank club — `samples/s00_blank_club.xml` (VERIFIED)
Root `<record>` with `list verf`, `list db_changes`, `EDvb=1`, `EDfb=""`, `version=3733`, `rule_group_version=1639`, `beta=false`, `orvs="2600"`, `svvs="2600"`. The create record: `database_table_type=55`, `db_unique_id=4294967297`, `property=1094992978 ("ADDR")`, `new_value` = record{`database_table_type=3` (Club), `dcty=0`, `db_unique_id`}. Differs from FMME's 3721/1624 → header versions are build-specific, always copy from a fresh export.
Object id structure (VERIFIED): `db_unique_id = (random_id << 32) | unique_id`; editor UI shows Unique ID `2000778245` and Random ID `867550568`; 867550568·2³²+2000778245 = 3726101319187002373.

### E03 Differential name edits — `s01_names.xml` (VERIFIED)
Every GUI edit appends one record: `database_table_type`, `db_unique_id`, `property`, `new_value`, `version`, `db_random_id` (fresh random per record), `odvl` (old value) and flags `is_client_field` / `is_language_field`. The change list is an **append-only log**; last write wins. Property ids are **4-character ASCII codes** big-endian (e.g. 1131307373 = "Cnam").
Gotcha: Short Name auto-appends when typing the Name ("Globe FCGlobe") — needed Ctrl+A.

### E04 Multi-property differential — `s02_details.xml`, `s03_fin_infra.xml` (VERIFIED)
Distinct sentinel values per field made the mapping unambiguous (`src/fm26wb/xml_inspect.py` decodes):

| Field | 4CC | Type | Notes |
|---|---|---|---|
| Name / Short / Six-letter / Three-letter | Cnam / Csnm / Csxn / Cl3n | string | language fields |
| Year Founded | Cyfn | integer | optional: checkbox emits an "enable" record (value 1800, odvl null) first |
| Reputation | Crep | integer | default 1000 |
| Nation | Cnti | record{Nnat=id·(2³²+1), DBID} | Finland DBID **768** |
| City | Ccty | record{city=id·(2³²+1), DBID} | Helsinki DBID **1300363** |
| Balance | Ccba | integer | typed value stored raw |
| Transfer budget | Ctbu | integer | optional: enable record = `<real 0.000000>` + odvl null |
| Remaining player payroll budget (per week) | Crmb | integer | optional, same enable pattern |
| Attendance / Min / Max | Catd / Cmna / Cmxa | integer | |
| Training / Youth coaching / Youth facilities / Youth recruitment / Youth importance / Corporate | Ctlv / Cytv / Cyfb / Crcb / Cyim / CcfE | integer | scale 0–20 |

Nation and city ids were found through the editor's Search dialogs (Name filter; press Return in the filter field, "Apply Filter" alone did not refresh).
Currency: editor UI displays `£`; the typed number is stored unchanged. How the game converts to € is **HYPOTHESIS/unresolved**.

### E05 FMF save (VERIFIED)
`File > Save Editor Data As` (Local tab) writes `Football Manager 26\editor data\<name>.fmf`. 12 KB binary, opaque (not XML, compressed/encrypted container, magic differs). The dialog has a "Publish to Steam" button — **never used**. FMF cannot be produced by us directly; the pipeline is XML → editor import → editor saves FMF (consistent with FMME).

### E06 Generated XML imported (VERIFIED) — `src/fm26wb/builder.py`, `configs/globe_fc.json`
`output/globe_fc_v0.xml` generated from JSON (24 records) → Import → editor shows "Database Changes (24): Club 2000778245 Globe FC". Stadium-general page showed 500/500/500, Training 2, Youth 3/3/3/10/0 as configured. Re-export (`samples/r01_roundtrip.xml`) compared with `tests/compare_final_values.py`: **21/21 effective properties identical** (editor only adds an internal `id` field inside nested records). Saved as `samples/globe_poc_v0.fmf` (overwrote my own earlier `globe_poc_s03.fmf` in the game editor-data folder).

---
# PHASE 2 (2026-11-30, afternoon)
v0 frozen: `versions/v0/` (read-only attribute + `MANIFEST.sha256`). Backup of the earlier FMF: `backups/`.

### E07 Editor state caveat (VERIFIED)
After `Database Changes > Clear` the editor refuses further edits ("reload the database and apply the existing changes again as N have been deleted"). Import-then-edit sequence works after pressing *Reload Database And Apply Undeleted Changes*. Clearing an empty list and importing worked. The long-running editor is slow (2-15 s UI lag after filters).

### E08 Stadium (VERIFIED) — `samples/s04_stadium.xml`
New object via `Database > Stadiums > Add` (unique id 2000517723, random 618373392). Table type **21**. Properties: Snam name, Scpy capacity, Sscy seating capacity, Scti city (record city=id*(2^32+1), DBID). Link on the club: **Csti** = record{`stad` = *full 64-bit uid of the new stadium* ((random<<32)|unique), `DBID` = unique id}, odvl null. Rule: references to *new* objects use the full uid, references to *base* objects use id*(2^32+1). Stadium nation is derived from the city (no record). Minimum infrastructure: left every other stadium field at its editor default (pitch 105x68, grass).

### E09 Finnish competitions and team replacement (VERIFIED) — `samples/s05_swap.xml`
- Filtered Database > Competitions by Nation "Finland": 43 competitions. Domestic men's structure seen in Test Competitions: Finnish Premier League (`fin_prem`), Finnish First Division Championship, Finnish First Division (`fin_first`), four *Finnish Second Division Group A-D* (`fin_second…`), Finnish Cup, Finnish League Cup.
- Competition 33000117 = *Finnish Second Division Group B*, Competition Level 4, parent "Finnish Second Division (Men)", 10 teams: MuSa, P-iirot, FC Kiffen, HPS, PPJ, TPV, NJS, Ilves/2, Atlantis FC/A, HJS (team id 2000301786).
- *Teams > Swap* (replaces a team in the competition's team list; the replaced club is not deleted from the world): one record in table **25**, property **ctms** (competition team list), db_unique_id = competition id*(2^32+1), value = record{`lsop`=0, `value`=record{`new_value`=record{`Ttea`=new team full uid}, `odvl`=record{`Ttea`=old team ref}}}. The editor writes only this one change; the old club's own records are untouched.
- Choice (documented, user may change): replaced **HJS (2000301786)** in *Second Division Group B* — keeps 10 participants; HJS remains in the world DB. Reason: lowest level (4) in the DB, group already has 10 teams, HJS is not a reserve side ("/2", "/A" excluded).
- **Caveat (VERIFIED in Test Competitions):** the Second Division groups show `Stages = 0`, i.e. they are not part of the actively simulated structure by default; only Premier League and First Division (level 2) are. "Lowest *playable* division" therefore likely = level 2 unless the game is set up to load lower Finnish leagues (HYPOTHESIS, needs the game's New Game screen, which I was not allowed to operate). Moving Globe FC to the First Division is just another `replace_team` change.
- Editor-side competition test: `Test Competitions` with Finland / level 4 / Male, *Create New Test* then *Run To Date* 31/12/2025 finished with no error dialog. This only proves the editor accepted the structure; Globe FC standings were **not** inspected (group inactive), so promotion/relegation/calendar validity is **NOT confirmed**.

### E10 Generator v1 round trip (VERIFIED)
`configs/globe_fc_v1.json` -> `output/globe_fc_v1.xml` (31 records) -> Import (editor shows Stadium 5, Club 25, Competition 1 changes) -> Export `samples/r02_roundtrip.xml`: **27/27 effective properties identical**. FMF saved as `globe_poc_v1.fmf` (+ copy in `samples/`).

### E11 Currency / money units (VERIFIED in DB; mapping DOCUMENTED-by-observation)
`Database > Currencies`: UK Pound Sterling 1.000, Euro 1.157 (173 currencies) → base currency is GBP, rates are "units per GBP". Club money fields are labelled `(£)` and the typed number is stored unchanged → stored in **GBP**. Therefore EUR 100,000 = GBP 86,430 (100000/1.157), EUR 8,000/month = EUR 1,846.15/week = GBP 1,596/week (field `Crmb` "Remaining Player Payroll Budget (per week)"). Implemented in `world.to_stored`. Caveat: the rate shown is that of the loaded DB; whether the game applies the same rate and whether `Crmb` is the real "wage budget" must be checked in-game (HYPOTHESIS).

### E12 Rules menu / club restriction recon (VERIFIED UI, rest HYPOTHESIS)
- Editor `Rules` menu: Add Nation Rules, Add Club Continental Rules, Add International Rules, Convert To Advanced Rules, Revert To Basic Rules, Test Rules, Remove Rules → rules are attached to nations/continents/international competitions, not to individual clubs. No "add rule for club X" command exists. Nothing was added or changed.
- Athletic Bilbao (A. Bilbao (Men), id 1664) inspected read-only: no nationality/policy field on Details, Contract Types (only contract templates per team status/job), Finances. Distinguishing items: Local Region = País Vasco, Scouting Package = "Region - All", a list of *Current Affiliations / Validated Current Affiliations* (39 affiliated clubs, e.g. A. Bilbao B/C, Gernika, Barakaldo). The Basque-only policy is therefore probably game-code logic keyed on club/region + affiliations (HYPOTHESIS); Chivas not inspected.
- Competition pages have *Staff Policies*, *Media Policies*, *Contract Types* tabs; squad registration rules live in competition rule XML (strings `import_squad_registration_date_ranges`, `import_registered_teams`).

### E13 Game test — NOT PERFORMED
The game (Steam 3551340) was launched by me via Steam URI; when I requested permission to control `fm.exe` the user denied it. No career created, no squad/staff/finance/calendar check, no simulation. Old saves untouched. The game process I started may still be running; close it normally. Everything about auto-generated staff/players, free agents, youth intake and nationalities remains UNVERIFIED.

### Safety/ops notes
- Imports used `Documents\Sports Interactive\Editor 26\editor data\` and `...\Football Manager 26\editor data\` (copies of my XML and my FMF files `globe_poc_s03.fmf`, `globe_poc_v1.fmf` + `globe_fc_v1.xml`).
- The editor's `Save As` dialog lists Steam-workshop items of the user; only my own files were written.
- Editor unsaved changes that were cleared were all mine (experiments E02-E09); the one pre-existing blank club at session start was replaced earlier in Phase 1.

## Open after Phase 2
- Game-side verification (blocked by permission): empty-club start, auto-staff, free agents, youth, calendar, finances, 2030 sim.
- Whether level-4 leagues are active in a normal new game; alternative placement in level 2.
- Per-club rule application (see CAPABILITIES §Rules).

---
# PHASE 2.5 / 3 (2026-11-30, evening)

### E13b Game test — PENDING (not failed)
User allowed game control for a separate test career, then asked to stop (`fm.exe` control cancelled, game test deferred to a separate session). Observed only: game UI = Russian, currency setting "€ - Евро", an existing user career (FC Twente) is present and was **not** touched; no new career was created; v2 (division placement) not created because it depends on the New Game league list → PENDING.
Incident: while the game window was behind the editor, one synthetic click landed in the editor on A. Bilbao > Details > Extinct; the confirmation dialog ("remove all staff and club links") was answered **No**; Database Changes stayed at 31. Lesson → `src/gui_tools/fg.ps1` (foreground-owner check) and `allwin.ps1` (z-order list) added; every GUI batch must check that the foreground window belongs to `editor`.

### E14 FMF container analysis (VERIFIED, read-only on copies)
Copied the user's 7 installed workshop/mod `.fmf` files to `research/mods_copy/` (copies only). All share header `02 01 61 66 65 2e 08 00 00 …`, entropy 7.98–8.00, no zlib streams → encrypted/compressed. Not decoded (no attempt to defeat the container). `src/fm26wb/fmf_probe.py`.

### E15 Rule vocabulary from editor.exe (DOCUMENTED, static strings)
See `docs/PHASE3_RULES_RECON.md` (squad-selection rules, squad size, foreign/home-grown counters, swiss_system, custom match plan, XML editor features). Raw list: `research/editor_strings_rules.txt`. Tool: `src/fm26wb/exe_strings.py`.

### E16 Public docs search (DOCUMENTED)
Advanced Rules can change subs, registration and work-permit rules per competition/nation (screenshot-only articles). No public XML schema found.

### E17 Tower of Icarus (item 7)
Download link not directly obtainable (302 to article page, session required); not bypassed. PENDING until user provides a legal copy.

### Phase 3 GUI experiments (E-rules) — PENDING
Planned queue in `docs/PHASE3_RULES_RECON.md` §5. Stopped before the first click because the editor's screen capture was unreliable (black region) while the user was working on the PC.

---
# PHASE 3.1 — toolkit (2026-11-30, no GUI / no game / no mouse)
- **E18 Toolkit built** (`docs/TOOLKIT.md`): normalising parser, semantic diff, patch extraction/apply, experiment catalog (exp001-exp004 seeded from existing editor exports, all `generated_equals_modified: true`), CLI, 32 passing tests (VERIFIED by running them).
- **E19 Mods** (`docs/MODS_ANALYSIS.md`): 9 mods classified from public Workshop text + names + structural header facts. VERIFIED structural regularities (12 files): fixed layout; `28 B5 2F FD` at payload_length+18; offset-25 flag = 0x00 only for *Remove international friendly v4.0* and *UEFA Super League* (HYPOTHESIS: flag = "has database changes"). No container was decoded.
- **E20 Batch FMF→XML** (`docs/BATCH_FMF_TO_XML.md`): no command-line interface found in editor.exe (only `--disable_threading_optimisations`); official route = Load Editor Data → Export (menu items VERIFIED, chain itself PENDING).
- **E21 Manual experiments** (`docs/MANUAL_EXPERIMENT_ADVANCED_RULES.md`, `scripts/manual_experiment_prepare.ps1|cleanup.ps1`): A (load competition-only mod, export, diff) ≈12 clicks; B (change one Advanced Rule) ≈15 clicks. Scripts NOT run by me.
- Tower of Icarus v4.0 copy (provided by the user) is now in `research/mods_copy/`; untouched, not decoded.

---
# PHASE 3 practical (2026-11-30, GUI driven by Claude with Discord closed)
Full write-up: `docs/PHASE3_ADVANCED_RULES_FINDINGS.md`. Samples: `samples/phase3/a0..a10`, experiments `experiments/exp005..exp008`.
- **E22 GUI fix:** clicks were ignored by the freshly restarted editor while Discord (overlay window "Discord Overlay") was running; after Discord was closed and the editor restarted (database dialog: choose "26.2.0 Update"), all clicks worked. Note: databases 2620 vs earlier 2600 samples.
- **E23 Rules are in the XML export** (basic Nation Rules = `rule_group`; Advanced Rules = `files` list of comp XML) — VERIFIED.
- **E24 XML import/export and FMF round trips preserve rules** (basic and advanced) — VERIFIED (a1==a2, a1~a3, a6~a7, a9~a10).
- **E25 Programmatic edits confirmed:** basic rule day_of_month 30→29 (seen in editor UI) and advanced rule max_squad_size 68→67 (seen in re-export) — VERIFIED.
- **E26 Tower of Icarus (user's copy):** Gibraltar Advanced Rules with 8 divisions, 2 961 db changes; replacement mechanism = `ctms`/`Cdvi`.
- **E27 Refuted:** header flag byte = "has db changes".
- Game tests: PENDING.

---
# PHASE 4 (2026-11-30, evening) — engine limits
Docs: `ENGINE_CAPABILITIES.md`, `docs/ARCH_TOWER_OF_ICARUS.md`, `docs/ARCH_ESTONIA_UEFA_FINLAND.md`. Toolkit frozen as `versions/v2` / tag `toolkit-v2` before the phase. Third-party exports kept local (`research/exports_local`, `research/tower_export`, git-ignored).
- **E28 Test Rules:** needs saved data; runs per division level (or All). Portugal original: 4/4 verified (~2.5 min); Portugal with `max_squad_size` 68→67: 4/4 verified; saved FMF (`zz_pt_orig`, `zz_pt_mod`) has no unverified-rules warning; status survives FMF reload. Verification stored as `verf` on each level + `generated_start_date_rules` (compare `v1_verified_mod` vs `a9`). Editor-level only; game PENDING.
- **E29 Estonia D6:** 6-level pyramid, groups at levels 4–5, playoffs, shadow U18 reserve leagues, squad rules (non-EEC, homegrown), cups; mod saved on an older DB (warning dialog).
- **E30 Tower of Icarus:** analysed (imitation of Swiss: 10-stage divisions, 8 single-leg cup rounds feeding a league table, no draws, vessel nation Gibraltar).
- **E31 UEFA Super League:** no Advanced Rules; db-change driven continental restructuring (copied comps, `ctms`, club list ops).
- **E32 Finland:** wizard options; 3 active levels, Second Division `comp_inactive=true`; exp010 programmatic activation → 4th level recognised by Test Rules but **validation FAILED** (promotion/relegation mismatch, "Flexible Format Rules" hint). Not solved.
- **E33 Toolkit bug:** parser crashed on db_changes records without `new_value` (UEFA mod); fixed in working copy (`absent` value) — frozen v2 unchanged → will be v3.
- Game tests: PENDING.

## Phase 5 — Estonia Rebuild (2026-12-07)

- No full Timo Estonia base found (only his D2 item, not installed). Installed "Estonia D6" is by another author; used as stand-in. Original copied to backups/ with matching SHA-256.
- Estonia module pipeline added (src/fm26wb/estonia, configs/estonia.json). 45 tests OK. B0, B1 A/B/C, B3 built; structural checks only.
- Found and fixed in the calendar transform: weekday snapping reordered playoff legs; pre-season dates collapsed onto the season start.
- PENDING: editor import, FMF round trip, Test Rules, game simulation. B2/B4/B5 wait for user decisions.
- Details: docs/PHASE5_ESTONIA_PLAN.md and docs/ESTONIA_*.md.

- 2026-12-07: D6 accepted as Estonia base. Full export review (docs/PHASE5_REVIEW.md); D6 contains the team-add op (ctms lsop=0); 2 overlapping CSrs fields with UEFA Super League; calendar now also moves date_range, youth leagues, basic rules (46 tests OK). Editor session prepared, not run (docs/ESTONIA_GUI_SESSION.md).

- 2026-12-07: B3.1 and registration D built; fixed missing winter break in B3; editor session NOT run (Discord running). Results: docs/PHASE5_B3_RESULTS.md. 47 tests OK.

- 2026-12-07 (work computer, no GUI): universal ruleset reader and checks, selector-based modules, 20-season static calendar check, 11-entry payment table (none applied), club generator modes. 63 tests OK. 10 builds, no new static problems; Test Rules and game NOT RUN. Home guide H1–H14, PowerShell scripts and portable package added; home scripts 1-3 run on a throwaway unpacked copy with a stand-in editor data folder. Steam returned HTTP 429, so Workshop comments were not read. Frozen as versions/v3.

## 2026-12-07, home session

See docs/HOME_SESSION_2026-12-07.md. Editor only: D6 original and D6+B3.1 pass Test Rules (6/6); mikelinho original FAILS (II liiga B relegation playoff, 2 of 3 teams).
