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

## Not done / open (be honest)
- Not verified: stadium object (table 21 per FMME, DOCUMENTED only), placing Globe FC in a Finnish lowest division and competition validity, Advanced Rules / registration rules, "0 auto-generated players" behaviour, € conversion, a test career in FM26, multi-season simulation, Tower of Icarus internals.
- No game career was started. No claim of a passing game test is made.
