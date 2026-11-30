# Phase 3 findings — do Advanced Rules survive XML export/import and FMF round trips?

**Answer: YES (VERIFIED in the official Pre-Game Editor, 2026-11-30, database "26.2.0 Update", editor build 23241532).**
Game test of any of this: **PENDING** (not performed; editor validation ≠ game test).

## Where rules live in the XML export (VERIFIED)
Root element of an export, beyond the `db_changes` log we used so far:
| Element | Content | Seen when |
|---|---|---|
| `<record id="rule_group">` | **Basic Nation Rules** of one nation: `nation`, `required_teams` (66), `season_update_day`, `start/end_date`, `reserve_type_*`, `fixture_rules`, `league_comps` (per league: `subs_rules`, `number_rounds`, promotion/relegation, `squad_fixture_rules` …), `cup_comps`, `use_game_rules` | after *Load Editor Data* of a mod with Nation Rules, or *Rules > Add Nation Rules* |
| `<list id="files">` | **Advanced Rules** = the real competition XML files: records with `file_type` = `nation` / `comp` / `parent_comp` / `comps` and full content (`stages`, `teams`, `fixture_rules`, `fate_actions`, `transfer_rules`, `loan_rules`, `work_permit_rules`, `squad_selection_rules` …) | after *Rules > Convert To Advanced Rules* (empty before) |
| `<list id="Coms">` | competition link data (398 records in Tower of Icarus) | Tower export |
| header: `XSvC` (save counter), `EdBr`, `EdDt` (save date), `verf` (versions), `orvs`/`svvs` | provenance of the data | always |
| `<list id="db_changes">` | the change log (unchanged format) | always |

Baseline export without rules: 243 bytes (empty header). Portugal basic rules: 45 KB. Portugal Advanced Rules: 742 KB. Tower of Icarus: 3.05 MB.

## Registration / squad rules are plain XML (VERIFIED, `samples/phase3/a6_advanced.xml`)
Inside a `nation`/`comp` file, group (e.g. `<string id="name" value="PREM"/>`) → `<list id="squad_selection_rules">` of records:
```xml
<record>
  <string id="type" value="max_squad_size"/>          <!-- also: homegrown_players_15_21_from_nation, under_23_players_in_squad, first_year_senior_players_in_squad, ... -->
  <string id="compare_type" value="less_than"/>       <!-- more_than | less_than -->
  <integer id="value" value="68"/>
  <boolean id="portuguese_with_b_team" value="true"/> <!-- optional qualifier -->
</record>
```
plus group-level `squad_selection_value`, `squad_selection_eligibility`, `use_squad_numbers`, `trialists_can_play_in_competitive_fixtures`; nation-level `work_permit_rules`, `transfer_rules`, `loan_rules`, `squad_number_registration_periods`; per-competition `subs_rules` (e.g. `five_from_nine_max_three_stoppages`). Foreign/home-grown rule type names are listed in `docs/PHASE3_RULES_RECON.md` (from editor.exe strings, DOCUMENTED).

## Experiments (all in `samples/phase3/`, scripts in `experiments/exp005-exp008`)
| # | What | Result |
|---|---|---|
| A0/A1 | baseline export; *Load Editor Data* `Remove international friendly v4.0` (a GDNimrod mod = **Portugal Nation Rules + 1 db change**, header `XSvC 8`, saved 14/3/2026) → export | **rules appear in the export** (`rule_group`, nation 788) — VERIFIED |
| A2 | reload DB → *Import* a1 → editor shows "Nation Rules – Portugal" with same dates → export | a2 == a1 except an internal `<unsigned id="id">` line — **VERIFIED persistence through XML import** |
| A3 | *Save Editor Data As* `zz_cycle1.fmf` → reload DB → *Load Editor Data* → export | a3 == a1 except `XSvC` 8→9, `EdDt`, internal id → **FMF → XML → FMF → XML round trip lossless** — VERIFIED |
| A4/A5 | **programmatic change** of one value (`season_update_day.day_of_month` 30→29, `make_modified.py`) → import → editor shows "Day Of Month 29" → re-export | a5 differs from a1 by exactly the one line (+ internal id) — **VERIFIED, confirmed in editor UI and export** |
| A6 | *Rules > Convert To Advanced Rules* (confirm dialog "extra settings, fewer validation checks, can revert") → export | `files` gets 28 records (1 nation, 19 comp, 6 parent_comp, 2 comps); 742 KB |
| A7 | reload → import a6 → editor Advanced Rules list (28) → export | only default-field additions (`ignore_minor_teams`, `use_min_or_max`, `next_season`, `verf`, `sub_league_table`, `branch`, internal id) and `PLgn` 0→"male"; no value lost — **VERIFIED persistence of Advanced Rules through XML** |
| A8/A9 | **programmatic change** of one registration rule: nation file, group PREM, `max_squad_size less_than` **68→67** (`exp007/locate_and_modify.py`) → import → export | a9 == a8; a7→a9 differs by exactly that line — **VERIFIED** (editor-export confirmation; the numeric field was not viewed in the Advanced-Rules detail UI) |
| A10 | save `zz_cycle2.fmf` → reload → load → export | a10 == a9 except `XSvC`, `EdDt` → **Advanced Rules survive FMF round trip incl. the modified value 67** — VERIFIED |
| T1 | load `Tower of Icarus by Nimrod v4.0` (user's own file) → export (`research/tower_export`, 3 MB, not committed) | see below |

## Tower of Icarus architecture (VERIFIED from its export; file by GDNimrod, user-provided copy, not redistributed)
- Advanced Rules for **Gibraltar** (nation 214394): 12 entries = nation file + 8 divisions "1º…8º – The Tower of Icarus (Men)" + helpers; editor title "(11/11 Division Levels Verified)". `files` = 1 `nation` + 11 `comp`; 752 `subs_rules`, 4 `squad_selection_rules`, 3 `max_squad_size`, stage types `league`×19, `cup`×73, `division`×8, `first_game`, `keep_seedings_apart`, `keep_nations_apart`, `position_comp_qualification`, `club_champions_cup`… The word "swiss" does not occur: the Swiss-like system is built from ordinary stages/cups/dependencies (HYPOTHESIS about intent).
- 2 961 db changes: 10 new objects of **table 23** (`SNna`/`SNsn` = names → likely Stage Names, HYPOTHESIS), 1 new club, 489 `Cdvi` (club → division) sets, 377 `Cldi`, 432 competition team-list ops `ctms`, 79 `chst`, 144 `DELE`, 63 `cext`. So replacing a participant = `ctms` list op / `Cdvi` as in exp004 (VERIFIED mechanism for one swap).
- Built for FM24 data (`orvs 2430`, `verf 24.3.0`), editor says all 11 levels verified on 26.2.0; `XSvC` 1956 saves.

## Corrections to earlier notes
- The mod `Remove international friendly v4.0` is **Portugal** nation rules (+1 competition nation change `cnti`, table 25), not a generic removal.
- Header flag byte (offset 25) is **not** "has database changes": my re-saved FMF with the same content has 0x03 while the original has 0x00 (REFUTED).
- Editor "Save" shows: *"No division levels have been verified in these rules – test the rules before saving to allow the use of these rules in the game"* → Advanced Rules must pass **Rules > Test Rules** to be usable in game (DOCUMENTED by dialog; the test itself not yet run by us).
- Input quirk: the editor ignores synthetic clicks while the **Discord overlay** is active (cause of the earlier "black spot"); with Discord closed everything worked (VERIFIED by before/after).

## Still open
Finland registration experiment (same mechanics, nation 768 — `Rules > Add Nation Rules` unexercised), Estonia D6, UEFA Super League exports, *Test Rules* pass for modified rules, game test (PENDING), per-club rules (still no evidence; rules attach to competitions/groups).
