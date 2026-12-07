# Architecture of "The Tower of Icarus" (GDNimrod, v4.0) — derived technical findings

Source: the user's own copy loaded in the official Pre-Game Editor and exported locally (3.05 MB; **not published**, kept in `research/tower_export/`, git-ignored). Everything below is our own analysis (`experiments/exp008`, `exp009`, ad-hoc queries). Status labels per claim.
Game test: **PENDING**.

## One-page schema
```
                    Nation = Gibraltar (214394)  ── Advanced Rules, 12 files: 1 nation + 11 comp   [VERIFIED]
                    "11/11 division levels verified" in the editor (Test Rules passed)           [VERIFIED]
                    │
   db_changes (2 961 records)                         Rules (files)
   ├─ 130 clubs: Cbni (based nation) and Cccn         ├─ 8 division comps "1º…8º – The Tower of Icarus (Men)"
   │  (continental-cup nation) set to Gibraltar        │    each: 16 teams, 10 stages
   │  → they leave their national league system        │    stage 0  hidden league (hide_stage, custom_fixture_plan, 3 pts)
   ├─ 489 Cdvi + 377 Cldi: club → division /           │    stage 1  visible league table (2 pts per win, no draws)
   │  last division                                    │    stages 2‥9  eight single-leg CUP stages "rounds 1‥8"
   ├─ 432 ctms (+79 chst): competition team lists /    │      16 teams → 8 matches, extra_time + pen → no draws
   │  history                                          │      teams = get_league_stage_teams(stage 0, positions 0‥15)
   ├─ 63 cext = true (national comps made extinct)     │      process_cup_results_into_stage = 1  (results feed table)
   ├─ 144 DELE (competition objects) + 10 table-23     │
   │  DELE (stage names)                               └─ division_levels: 11 entries (8 with number_child_competitions=2)
   └─ 1 new Club, 10 new objects table 23 (names)
   plus 3 `club_champions_cup` comps (levels 8, 9, 10): cup, cup, league, 8-team knockout   [VERIFIED structure]
```

## Answers to the research questions
| Question | Finding | Status |
|---|---|---|
| How are the eight levels built? | Eight `division` comp files (level 0‥7), identical skeleton: 16 teams, 10 stages; levels registered in the nation file `division_levels` (11 entries incl. 3 helper levels) with `verf` (verified) marks | VERIFIED |
| How are opponents determined? | Each cup round (stages 2‥9) takes all 16 teams via `get_league_stage_teams` from **stage 0**, `seeding_method=using_position_in_stage`, positions 0‥15, then the cup draw pairs them (8 matches/round) | VERIFIED (structure); exact pairing function (adjacent-position vs random draw) HYPOTHESIS |
| How are stages implemented? | stage = `league` or `cup`; cup stage `rounds` list (number_matches, number_legs=1, `match_rules: extra_time, pen`, fixed Friday dates), league stage with `sort_rules`, `qualification`, `relegation`, `prize_money`, `fate_actions` | VERIFIED |
| Real Swiss system or imitation? | **Imitation.** No `swiss` token anywhere in the XML; it is 8 sequential single-leg cup rounds whose results are processed (`process_cup_results_into_stage=1`) into one league table. (The editor binary does contain a `swiss_system` identifier – used by something else, not by this mod.) | VERIFIED (absence) / HYPOTHESIS (reason) |
| Points | stage 1: `points_for_win=2`, `points_for_extra_time_win=2`, `points_for_penalties_win=2` (stage 0: 3/3/3, hidden) | VERIFIED |
| Draws excluded? | Yes in effect: every cup tie uses extra time then penalties, and the table gives the same points for a win after ET/PEN → a match always has a winner | VERIFIED |
| Promotion / relegation | league stage `qualification` ranges (positions 0‑1 and 2‑3 `qualified`, 4‑5 `promoted`) and a `relegation` entry pointing to the lower division competition; continental qualification through `position_comp_qualification` / `set_continental_cup` fate actions | VERIFIED (structure) |
| How are clubs removed from national leagues? | by data, not rules: their **nation fields** (Cbni, Cccn) are reassigned to Gibraltar, national competitions marked extinct (`cext`), team lists edited (`ctms`) | VERIFIED |
| Participation in other competitions | continental fate actions on stage 1; domestic cups/league cups of original nations are untouched except extinct flags (HYPOTHESIS for cups) | PARTIAL |
| Can the number of participants / divisions be changed? | participants: edit `number_teams`, `required_teams` (min/max=16) and the 16-team lists; divisions: add a `division` comp file + `division_levels` entry + relegation/qualification links + Test Rules | HYPOTHESIS (mechanism seen; not executed on Tower) |
| Can a new club replace an existing participant? | yes with the verified `ctms lsop=0` replace operation (exp004) plus the club's `Cdvi`/`Cldi`/`Cbni`/`Cccn` fields (all VERIFIED as property types in this mod) | VERIFIED mechanism, not executed on Tower |
| Registration rules | only 4 `squad_selection_rules` blocks, 3 `max_squad_size` entries in the whole mod → rules are minimal; changing them = editing those values (same as exp007) | VERIFIED |

## Build recipe distilled (for the generator)
1. Choose a vessel nation (here Gibraltar) and write Advanced Rules for it: `nation` file + one `comp` file per division.
2. Stage template "Swiss-like round table": hidden league (stage 0) → visible league (stage 1) → N cup stages (one per round) with `process_cup_results_into_stage`.
3. Move clubs by db_changes: nation fields, `Cdvi`/`Cldi`, `ctms`; remove originals from domestic comps with `cext`/`ctms`.
4. Run **Test Rules** until `(N/N Division Levels Verified)`, save FMF.
Limits: no engine-level Swiss pairing; schedules are fixed-date cup rounds; all of this is untested in a game (PENDING).
