# ENGINE_CAPABILITIES — what the FM26 competition/rules engine can express (as observed in the Pre-Game Editor)

Evidence base (2026-11-30): editor build 23241532, database "26.2.0 Update", Portugal rules (original + programmatically edited), Estonia D6, Tower of Icarus v4.0, UEFA Super League, Finland (editor-generated), editor binary strings.
Status labels: **VERIFIED** (observed/experiment in editor) · **DOCUMENTED** (source text/strings) · **HYPOTHESIS** · **UNSUPPORTED**.
**Every game-side statement is PENDING** — editor validation (Test Rules) is not a game test. Third-party XML is not reproduced; examples are described by structure/ids.

## 0. Pipeline facts that all mechanics share
| Item | Detail | Status |
|---|---|---|
| XML export carries rules | basic `rule_group` (Nation Rules); Advanced Rules in `<list id="files">` (`file_type` nation/comp/parent_comp/comps) | VERIFIED |
| Round trip | XML import→export and FMF save→load→export preserve rules; editor only adds default fields (`verf`, `ignore_minor_teams`…) and normalises e.g. `PLgn` | VERIFIED |
| Programmatic edit | any value editable by text/tree edit, imported, re-exported identically | VERIFIED (2 values) |
| Validation | `Rules > Test Rules` per division level (or All) simulates competitions (≈2.5 min for 4 Portuguese levels); needs saved data; result stored as `<list id="verf"><string value="26.2.0"/>` on each level + `generated_start_date_rules` on the nation; title shows `(n/N Division Levels Verified)`; unverified rules trigger a warning on save and are "not usable in the game" per editor text | VERIFIED |
| Verified + saved FMF | Portugal original 4/4 and Portugal with `max_squad_size` 68→67 4/4; status survives FMF reload | VERIFIED (editor) / game PENDING |
| DB-version coupling | loading an FMF made on an older DB shows a warning; `verf` records the DB version | VERIFIED |

## 1. Mechanics catalog
### 1.1 Squad registration limits (size, foreigners, EU/non-EU)
- **Purpose:** limit registered/selected players. **XML:** nation/comp file → `fixture_rules[i].squad_selection_rules` list of `{type, compare_type (more_than|less_than), value, [qualifier booleans]}`; group-level `squad_selection_value`, `squad_selection_eligibility`, `use_squad_numbers`; competitions link via `fixture_rules_index`; registration windows `squad_number_registration_periods`.
- **Types seen:** `max_squad_size`, `non_eec_players_in_squad`, `non_eec_players_in_match_squad`, `under_23_players_in_squad`, `first_year_senior_players_in_squad`, `homegrown_players_*`; strings in the binary add `all_foreign_players_in_squad|match_squad|11|starting_11|on_bench`, `all_foreign_gks_in_squad`, regional exceptions (DOCUMENTED).
- **Examples:** Portugal PREM `max_squad_size less_than 68` (+`portuguese_with_b_team`); Estonia `non_eec_players_in_match_squad less_than 3`.
- **Generation:** edit/insert records. **Validation:** edit 68→67 passed Test Rules 4/4 (VERIFIED). **Limits:** rules attach to competition groups / division-level ranges, never to a single club (no per-club key found) → per-club caps UNSUPPORTED by rules. Status: VERIFIED.

### 1.2 Home-grown / academy requirements
- **XML:** same list; types `homegrown_players_<minAge>_<maxAge>_from_club|nation[_N_years][_in_11|_in_match_squad]`, `homegrown_players_from_club_or_nation`, `…_ignore_loans_from_club_in_squad`, `non_homegrown_…`. **Examples:** Estonia `homegrown_players_0_21_from_nation_in_match_squad more_than 4`, Portugal `homegrown_players_15_21_from_nation more_than 10`. **Generation:** edit values / add records (not executed). Nation must define a home-grown type (error string in binary, DOCUMENTED). Status: VERIFIED structure, edits HYPOTHESIS.

### 1.3 Substitution rules
- **XML:** `subs_rules` string per stage/round, e.g. `five_from_nine_max_three_stoppages[_and_extra_time_sub]`, `five_from_seven…`, `three_from_seven`, `five_from_eleven…`. Valid set not enumerated (taken from DB); year-dependent variants exist. **Generation:** string replace (value not changed in our tests; HYPOTHESIS that arbitrary strings validate). Status: VERIFIED structure.

### 1.4 Multi-level pyramids (division levels)
- **XML:** nation file `division_levels` (ordered competitions with `verf`, optional `number_child_competitions`), `competitions`, per-level `comp`/`parent_comp` (`level`, `type=division`, `comp_inactive`), `required_teams` (min/max/backup teams per competition), `default_division_level` (Finland=2). **Examples:** Estonia 6 levels, Portugal 4 (+ youth), Finland 3 active + 1 inactive, Tower 8 + helpers.
- **Generation:** new level = new comp file + `division_levels` entry + `required_teams` + links (see 1.5). **Validation:** Finland experiment: Test Rules recognised the new 4th level but **failed** until promotion/relegation counts match (see section 2). Status: VERIFIED structure; new level creation HYPOTHESIS (validation unresolved).

### 1.5 Promotion, relegation, playoffs
- **XML:** stage `fate_actions` (`set_league_fate`: winner → promoted/champions; `lower_division_top_playoff_teams`: promotion/relegation playoff parameters), league stage `qualification` (position ranges → `qualified`/`promoted`), `relegation` list pointing to lower competition, `promotion_places`, `relegation_places`, `number_extra_lower_teams_to_be_promoted`, `b_teams_cannot_be_promoted`. **Validator:** adjacent levels must agree (error text quoted in section 2). Status: VERIFIED.

### 1.6 Regional leagues / groups
- **XML:** stage `type=group` with `group_rules: regional_groups, use_local_regions`, `number_groups`, `group_data`, `group_name_type`; parent_comp with child competitions (`number_child_competitions`, Finland Second Division groups A–D). **Example:** Estonia levels 4–5, Finland Second Division. **Generation:** HYPOTHESIS (copy an existing group stage). Status: VERIFIED structure.

### 1.7 Multi-stage tournaments
- **XML:** comp `stages` list: types `league`, `cup`, `group`; per stage `number_teams`, `requirements`, `teams` selectors (`get_league_stage_teams` with `seeding_method`, positions), `rounds` (matches, legs, replays, `match_rules: extra_time, pen`, dates), `fate_actions`, `process_cup_results_into_stage`, `hide_stage`, `custom_fixture_plan`. **Examples:** Estonia league→playoff, Tower 10-stage divisions. Status: VERIFIED.

### 1.8 Swiss-system formats
- **Engine:** `swiss_system` identifier exists in the binary (DOCUMENTED); community builds of 36-team 6-match Swiss exist, playoff ranges are "very hard" (public comments).
- **Tower of Icarus:** **imitation** = N sequential single-league-cup rounds with results processed into a table; no draws via extra time + penalties and identical points per win (VERIFIED). A true Swiss pairing generator in XML: HYPOTHESIS (not located in any examined file).

### 1.9 Draw elimination / points
- **XML:** `points_for_win|draw|defeat`, `points_for_extra_time_win`, `points_for_penalties_win`, `match_rules: extra_time, pen, allow_cancelling_of_extra_time`. Status: VERIFIED.

### 1.10 Dynamic (per-season) rule changes
- **XML:** comp `year`, `year_interval`, `base_year`; `valid_years` overrides (team counts, `comp_inactive|comp_active`); variant competitions switched per year; stage dates carry `year`. **Example:** Portugal "Second League (2025 only)" variant; Finland year-valued subs rules. **Generation/validation:** none executed. Status: VERIFIED fields, semantics HYPOTHESIS.

### 1.11 Reserve / youth leagues
- **XML:** nation `reserve_leagues` (`reserve_teams: u18|u19|u20|u23`, `type: shadow|regional|custom`, `number_teams`, `number_dates`, `level`), `reserve_type_*` in basic rules, `b_club_types`. Status: VERIFIED.

### 1.12 Artificial pyramids / vessel nations
- **Tower of Icarus:** clubs' `Cbni`/`Cccn` set to a vessel nation (Gibraltar), original comps `cext`, `ctms` team lists; Advanced Rules for that nation. **UEFA SL:** same idea on continental comps via db changes (copied comps, `ctms`, `Crty/CSrs`). Status: VERIFIED structure; game PENDING.

### 1.13 Cross-border / international competitions
- **XML:** continental competition objects (table 25) with `ctms` participant lists, `levl`, `dbty`, `crep`; fate actions `position_comp_qualification` (`continental_qualifier`), `set_continental_cup`; Rules menu offers "Add Club Continental Rules" / "Add International Rules" (not exercised). Status: VERIFIED structure (UEFA SL), rules menus HYPOTHESIS.

### 1.14 Individual club restrictions
- Club-level fields exist (Details: `Cdvi`, nation fields, finances) but **no club-specific nationality/registration restriction key found** in Portugal/Estonia/Tower/UEFA; Athletic Bilbao shows no policy field. Status: **UNSUPPORTED (no evidence)**; fallback: external validator or putting a single club in its own competition (changes all its matches).

### 1.15 Financial rules and prize money
- **XML:** league stage `prize_money` list (17 entries in Tower), `initial_tv_money`, `parachute_money`, `typical_prize_money`, `tv_dates`; db_changes on club finances (verified earlier: balance, budgets); wage/transfer caps via `MAX_SALARY_CAP_WAGE` rule class (DOCUMENTED strings only). Status: VERIFIED fields; salary cap HYPOTHESIS.

### 1.16 Competition removal / activation
- Remove: db change `cext=true` (extinct) / `DELE`; deactivate: `comp_inactive=true`; activate: `comp_inactive=false` + `division_levels` entry (+ valid links). Status: VERIFIED fields (Tower, Finland); full activation validated: not yet.

## 2. Known validation messages (Test Rules / dialogs)
- "No division levels have been verified in these rules – test the rules before saving to allow the use of these rules in the game" (save warning).
- "You must save your changes first before the advanced rules test can be started".
- "Promoted and relegated teams do not match up for X (n relegated) and Y (m promoted) … make sure Y uses Flexible Format Rules".
- "This file was last saved from an older database. Some database changes or custom competitions may fail with a new database".

## 3. Practical limits discovered
Rules are per nation/competition; verification is per division level and ~30–40 s per level; rules and db_changes live in one XML; FMF is an opaque container (only the editor reads/writes it); everything must go through "XML → editor → FMF".

## 4. Open questions (next experiments)
Finland level 3 promotion/relegation wiring; `valid_years` indexing; adding a new division from scratch; `swiss_system` usage; Club-Continental / International rule menus; game-side confirmation of every item.
