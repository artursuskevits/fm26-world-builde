# FM modding repos research (2026-11-30)
Method: gh CLI unavailable; used GitHub API + raw.githubusercontent via WebFetch (summarised by a small model; verify critical IDs against source). Nothing downloaded or executed.
Labels: DOCUMENTED = from repo source/docs/web page; HYPOTHESIS = inference.

## Summary table
| Repo | License | Last push | FM version |
|---|---|---|---|
| AlessandroCarcangiu/fm-pre-game-massive-editor (FMME) | none (null) | 2026-04-05 | FM26 (header 3721/1624, editor sample 3722/1625); fm-2024 json dir also present |
| awesomeaidan76/Retro-FM-Workbench-V0.1 | none | 2026-09-25 | FM26 (experimental XML); description mentions FM24 |
| imdoamaral/football-manager-xml-converter | none stated | 2026-11-30 | FM21 -> FM24 only; FM26 NOT covered |

DOCUMENTED: GitHub API license = null for all. HYPOTHESIS: no license = all rights reserved; reusing code needs author permission. Facts/IDs are not copyrightable but copying files is risky.

## 1. FMME (most valuable)
Purpose (DOCUMENTED): Python/NiceGUI app; import CSV/JSON/XLSX/XML rows for 9 entities (person, club, stadium, city, competition, award, derby, injury, media_source); export an FM26 Pre-Game Editor import XML. Unknown columns raise errors; only assigned values are exported. 0 open issues, 6 stars. Docs in EN/IT.

### XML format (DOCUMENTED: README-en, settings/template_fm_export.xml, parser/xml.py)
Header template (root record):
```xml
<record>
  <integer id="version" value="3721"/>
  <integer id="rule_group_version" value="1624"/>
  <boolean id="beta" value="false"/>
  <string id="orvs" value="2600"/>
  <string id="svvs" value="2600"/>
  <list id="verf"/>
</record>
```
`<list id="db_changes">` is appended (xml.py: `Et.SubElement(record,"list",id="db_changes")`); each change is a `<record>` child. Editor-generated sample had version 3722 / rule_group_version 1625 (README inconsistency).
Element types: integer, large, unsigned, string, boolean, date(day,month,year), colour(red,green,blue,alpha), record, list. Fields are `<type id="name" value="..."/>`.
Two record templates per entity (settings/*.yaml `xml_templates`):
- template_new_item (create):
```xml
<integer id="database_table_type" value="55"/>
<unsigned id="property" value="1094992978"/>   <!-- ADDR creation marker -->
<record id="new_value">
  <integer id="database_table_type" value="3"/>   <!-- entity's own table -->
  <large id="db_unique_id" property="db_unique_id"/>
</record>
```
(club.yaml outer db_unique_id is the constant 4294967297 = 2^32+1. Persons add `dcty`: 1 non-player / 2 player per converter repo.)
- template_property (set value): `database_table_type`, `db_unique_id` (large), `property` (unsigned), `new_value` (typed per property; enums stored as integer code, sometimes string).
Record identification (DOCUMENTED): `db_unique_id` large int; new objects use entity `id_start_from` (first free ID read from the Editor's Add form). Club id_start_from=2000778245; Award walkthrough 2000315621 vs sample 2000506483. FMME warns values must be re-checked after each DB update.
Table IDs (DOCUMENTED): 55 create container; 3 Club; 7 Media Source; 21 Stadium; 0 Award example. Conflict: converter repo says 3 = clubs+competitions, 21 = boolean flags, and Retro workbench uses 7 for persons. HYPOTHESIS: table IDs differ per version (FM21/24 vs FM26); only FMME's are FM26-sourced; verify by exporting from the FM26 editor.
Discovery method (DOCUMENTED): change a value in the Editor, export, read the last `<record>`.
Mapping JSONs (mapping_codes/*.json: club 4.8MB, city 2MB, stadium 2.3MB, competition, nation, continent) map names to FM ids (e.g. Norway 786). fm-2024/*.json also present (clubs, divisions, nations).
Workflow (DOCUMENTED): Import file -> edit -> Export export.xml -> FM Editor File > Import -> Save Editor Data As (.fmf). Combine exports via "Merge Editor Data".
Editor data directory: NOT specified by FMME.

### Club properties (settings/club.yaml; DOCUMENTED, via fetch summary)
Finances: balance 1130586721; transfer_budget 1131700853; maximum_wage_allowed 1129142085; remaining_player_wage_budget 1131572578; rich_benefactor 1130918756 (enum 0 none .. 4 underwriter); in_administration 1130456173 (bool); stadium_rental_per_year 1131639417; average_match_ticket_price 1131246704; average_season_ticket_price 1130460016; number_of_season_ticket_holders 1131639912; special_season_tickets sold/price/start/end 1131639636/1131639632/1131639635/1131639621; transfer_embargo start/end/appeal/age 1130722148/1130718564/1130717540/1131701569.
Infrastructure: stadium 1131639913; training_ground 1131705193; attendance 1130460260; min/max attendance 1131245153/1131247713; training 1131703414; youth_coaching 1132033142; youth_facilities 1132029538; youth_recruitment 1131570018; youth_importance 1132030317; corporate_facilities 1130587717. stadium_move: new_stadium 1131638126, alternative_stadium 1131638369, leave_date 1131637860, move_in_date 1131637348. Others: city 1130591353, year_founded 1132029550.
HYPOTHESIS: property IDs are 4-char codes packed big-endian ASCII (1094992978 = 0x41444452 = "ADDR"), consistent with the converter repo's FourCC naming (Pfna etc.). Verify by hex-decoding.
Rules: no Advanced Rules support in FMME; only a competition entity (settings/competition.yaml, not read in detail).

## 2. Retro-FM-Workbench-V0.1
Purpose (DOCUMENTED): Python 3.11+ desktop tool; normalises old CM/FM data (CSV/JSON/XLSX), matches to an FM26 roster, validates, exports FMME-compatible CSV/JSON; "experimental FM26 XML export". Cannot read FM12/CM06 .dat. 7 files, 0 stars; includes a .pyc (do not run).
XML code (DOCUMENTED): skeleton copying FMME header (3721/1624, orvs/svvs "2600"), create container 55 + property 1094992978, person_table_type 7, dcty 0, person_id_start_from 900000000000000000, `property_ids` EMPTY by default, values written as string except boolean. Author says IDs vary by version; recommends FMME.
HYPOTHESIS: adds no verified knowledge beyond FMME; person table 7 conflicts with FMME (7 = media source) so likely wrong. No clubs/finance/infrastructure/rules logic.

## 3. football-manager-xml-converter
Purpose (DOCUMENTED): scripts to split a 483MB FM21 differential XML patch (retro 2001/02 DB) by country and convert to FM24 editor format. README: FM21 to FM24; FM26 not covered. CLAUDE.md plus reference/ docs hold the knowledge.
DOCUMENTED format knowledge (FM21/24):
- Layout: line 1 `<record>`, header, `<list id="db_changes">` of `<record>` entries, closing `</list></record>`.
- Table types: 0 award history, 1 persons, 3 clubs/competitions, 9 nation finance-like (NTRv/NWGv), 21 boolean flags, 25 competition history, 55 creation container.
- Property FourCC ids: Pcti 1348695145 (person current contract), Pnti 1349416041, Plhs 1349281907 (career history), Cdvi 1130657385 (club division), Clhs 1131178099, ADDR 1094992978, Pfna 1348890209, Psna 1349742177, Pdob 1348759394, PDtc 1346663523, DELE 1145392197. Also Ttea, Nnat, Cext, Cnam, Cfvp, Cdsp, Cafl, Clgl, CIcl, plwn.
- uid: `db_unique_id = (hi<<32) | entity_id`; base entities hi==id so uid = id*(2^32+1); created entities random hi. Competition and nation ids share one namespace.
- References: FM21 `<integer id="Ttea" value="N"/>`; FM24 `<large id="Ttea" value="N*MULT"/>` plus `<integer id="DBID" value="N"/>` in new_value.
- ADDR create record: table 55, constant db_unique_id 4294967297, property 1094992978, new_value{database_table_type, unsigned dcty (2 player, 1 non-player), db_unique_id}.
- List ops `lsop`: 0 add row, 1 set column, 2 delete row (olvl must match stored row exactly), 3 clear list, 4 duplicate row. olvl/odvl = old value checks (merge rejects mismatched odvl; naming meaning is HYPOTHESIS).
- FM24 footer: EDvb/EDfb, version 3569, rule_group_version 1536, orvs/svvs 2430; header/footer must be copied from an editor-saved file or an "old database" warning appears.
- Merge rejects identity fields (name, DOB, nationality) for persons already in base DB; need new ids.
- .fmf is proprietary binary, so XML is the practical route.
- Clubs/finance/infrastructure: not handled (only Cdvi, Cext, history). Rules: only league-size load errors (e.g. FM24 Serie B requires 20 teams).
- reference/ids_confirmed.md: FM21 nation ids (Italy 776, Spain 796, England 765, Scotland 793, Portugal 788...), competition ids (Serie A 32, B 33, Premier League 11...), club ids (Roma 1100, Barcelona 1708...). HYPOTHESIS: base ids may be stable into FM26, unverified.

## 4. Other public docs (web)
- DOCUMENTED (sortitoutsi thread via search summary; page itself 403): FM26 ships two DBs: editor `db/2600`, game `db/2620`; editor data may differ from game. Matches orvs/svvs "2600".
- DOCUMENTED (master1gor AFC rules readme): per-nation .fmf files contain divisions, cups, teams and rules (transfer windows, registration, TV dates, match rules, prize money); built for DB 26.2.0; copy to "Editor Data" folder, tick under Database > Editor Data Files; DB path `[FM26 install]\shared\data\database\db\2600\dbc\permanent\`.
- DOCUMENTED (search summary of a sortitoutsi guide): Editor Data folder inside FM26 install dir; Mac users report detection problems. Not independently fetched.
- DOCUMENTED (fmprojects.substack "Advanced Rules Editing", Apr 2024, FM24-era): Advanced Rules reached from the pregame editor; can change substitution and registration rules per competition, EU/work-permit settings. No file structure.
- DOCUMENTED (SI bug tracker FM23): exported XML cannot simply be dropped into editor data folder; import via editor then save as .fmf.
- Official FM26 editor is a free Steam Tool. No official public documentation of db_changes XML or Advanced Rules XML found.

## Gaps / next steps (HYPOTHESIS)
1. Verify FM26 property IDs/table IDs by exporting from the real FM26 editor; hex-decode to FourCC.
2. Advanced Rules XML: no public doc; reverse by editing one rule and exporting.
3. New club: create record (table 3) + name, nation, city, division, finances, stadium link (stadium table 21 per FMME); full required-field set unknown.
