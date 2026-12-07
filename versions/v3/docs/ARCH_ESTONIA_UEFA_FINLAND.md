# Estonia D6, UEFA Super League, Finland — derived findings

All from local exports of the editor (third-party XML not published). Game test: **PENDING**.

## 1. Estonia D6 (6-level pyramid; Advanced Rules for nation 766; 189 KB; 94 db changes; "Not Verified" as shipped)
Structure of the nation file (`file_type=nation`): `division_levels` (6 competitions, each with `verf`), `competitions` (9 = 6 divisions + main cup + cup + super cup), `required_teams` (per competition min/max teams: 10,10,10‑16,16,28,40; total 87+), `reserve_leagues` (6 "shadow" U18 leagues, one per level, `number_teams` 10/10/10/10/23/16, `number_dates`), `fixture_rules` (10 entries; each has `highest/lowest_division_level`, `competition`, `squad_selection_rules`, `squad_number_registration_periods`), `season_windows`, `transfer_windows`, `start_date_rules`, `generated_start_date_rules`.
| Aspect | Finding | Status |
|---|---|---|
| Levels | 0‥5, `division` comps; levels 0‑2 = league stage (4 rounds, i.e. 4 meetings; 10/10/10‑16 teams) + 2-team playoff cup stage; level 3 = single league (2 rounds, 16 teams); levels 4‑5 = **group stage** (`group_rules: regional_groups, use_local_regions`, `number_groups`) + cup (playoff) stage | VERIFIED |
| Promotion/relegation | `fate_actions`: `set_league_fate` (winner → `promoted`/`champions`, per competition id) and `lower_division_top_playoff_teams` (promotion/relegation playoffs between adjacent divisions, with `number_top_playoff_places`, `promotion_places_in_lower_comp`, `number_bottom_playoff_places_in_upper_comp`, `number_winning_playoff_teams`) | VERIFIED |
| Regional divisions | levels 4‑5 use `group` stages with local-region grouping | VERIFIED |
| Reserve rules | `reserve_leagues`: type `shadow`, `reserve_teams: u18`, one league per division level, own team counts and date counts | VERIFIED |
| Registration | squad rules in `fixture_rules[i].squad_selection_rules`, e.g. `non_eec_players_in_squad less_than 5`, `max_squad_size less_than 30`, `non_eec_players_in_match_squad less_than 3|5`, `homegrown_players_0_21_from_nation_in_match_squad more_than 4`, `homegrown_players_from_nation_in_11 more_than 2`; competitions point at them with `fixture_rules_index` (−1 = none) | VERIFIED |
| Academy requirement | homegrown rules above (type name encodes age band and "from_nation"/"from_club") | VERIFIED |
| Cups | main_cup, cup, super_cup (`year=2025`, base 2000) with `rounds` lists | VERIFIED |
| Per-season changes | files carry `year`, `year_interval`, `base_year`; cups here start at `year=2025`; no `valid_years` used in Estonia | VERIFIED (fields); semantics of `year` HYPOTHESIS |
| Calendar | `start_date_rules`, `season_windows`, `transfer_windows`, per-stage `date_range` | VERIFIED (fields) |
Editor notice on load: "file was last saved from an older database; some database changes or custom competitions may fail with a new database" → mods are tied to DB version (VERIFIED dialog).

## 2. Dynamic per-season rules (Portugal basic/advanced samples + Estonia)
- Rule files have `year` (first valid year, 2000 = always), `year_interval`, `base_year`. Variant competitions in the list ("…(Default)", "…(2025 only)", "…(Compat)") are **separate comp files** switched by `valid_years`.
- `valid_years` (inside `parent_comp`/`comps`): ordered list of override records, e.g. `{minimum_number_teams, maximum_number_teams}` and `{competition:{DBID}, comp_inactive|comp_active=true}` → year-dependent team counts and activation of a competition variant. HYPOTHESIS for how list position maps to a season (not tested).
- Subs rules differ by year inside one competition (e.g. Finland uses `five_from_seven…` for later years and `five_from_nine…` earlier; year-valued fields 2022, 2024 present). VERIFIED fields; mapping HYPOTHESIS.
- Programmatic edit of one value + Test Rules + save works (Portugal `max_squad_size` 68→67, 4/4 verified).

## 3. UEFA Super League mod (4.3 MB export; 8 694 db changes; **no Advanced Rules**)
- Not rule-driven: `files` list is empty; only **basic Nation Rules for Gibraltar** + 6 `Coms` records.
- It rebuilds the continental pyramid through **database changes** on existing competition objects (table 25): ~16 competitions renamed/copied (`COPY`, `cnam/csnm/c3ln`, `dbty`, `levl`, `crep`, `HKEt`, min/max match values `cmnl/cmnw/cmxl/cmxw`): "UEFA Super League" (20 teams), "UEFA 2/3/4 League" (20 teams each), "UEFA Challenger League 1‑4" (~80 teams each), "UEFA Open Cup", "UEFA Amateur League" (750 teams); 1 886 team-list operations (`ctms`), 2 020 + 2 014 club list ops (`Crty`, `CSrs`), 1 771 contract-ish `Pcti` sets (person table 1), 189 `Cdvi` (club division) sets, 26 competitions `DELE`d.
- Qualification/distribution = which clubs are listed in which competition (`ctms` lsop 0 add / 2 / 3 other ops), with club↔division fields; interaction with domestic leagues is by moving clubs' division fields, not by qualification rules. VERIFIED structure; semantics of lsop 2/3 HYPOTHESIS.
- "(Verified)" in title: the Gibraltar basic rules are verified; the competition objects themselves are data.

## 4. Finland — activation of lower divisions (editor level)
- `Rules > Add Nation Rules` wizard: choose gender + nation (list "Current Nations" vs "Other Nations"); modes **"Create New Competitions And Rules"** and **"Add Lower Divisions And Cups To Existing Structure"**.
- Finland basic rules: 4 divisions listed (Premier League, First Division Championship, First Division, **Second Division**); Advanced Rules: `division_levels` has only **3** entries (competitions 129120, 2000228209, 129131), nation `default_division_level=2`; the Second Division is a `parent_comp` (id 145450, level 3, groups 33000117/118/120) with **`comp_inactive=true`** and is not in `division_levels`. ⇒ lowest *active* Finnish level in the shipped rules = level 2; Second Division is inactive (consistent with `Stages=0` in Test Competitions). VERIFIED.
- Experiment exp010: programmatically set `comp_inactive=false` and appended 145450 to `division_levels` → import OK → **Test Rules lists a 4th level "Finnish Second Division"** (VERIFIED), saved as FMF, **but the test FAILED validation** with: *"Finnish First Division (male): promoted and relegated teams do not match up for Finnish First Division (2 relegated) and Finnish Second Division (0 promoted) (extra teams requested = 0). Check that Finnish Second Division uses Flexible Format Rules."* ⇒ activation needs consistent promotion/relegation links (promotion places in the Second Division groups/parent) or "Flexible Format Rules"; **not yet solved** → status for "playable level 3 Finland": HYPOTHESIS (mechanism understood, validation unresolved).
- Globe FC consequence: stay in Second Division only after the activation passes Test Rules; otherwise place it in an active level (First Division).
