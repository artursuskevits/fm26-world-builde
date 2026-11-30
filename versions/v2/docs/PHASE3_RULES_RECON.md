# Phase 3 recon: competition rules (static / public-source part, 2026-11-30)

Status labels: VERIFIED (observed), DOCUMENTED (source text), HYPOTHESIS, PENDING (needs editor GUI or game), UNSUPPORTED.
GUI experiments (export → change one rule → export → diff) are **PENDING**: GUI automation was stopped because the screen capture of the editor was unreliable (large black region, editor not repainting) and the user is using the PC at the same time. Game tests: **PENDING** (not FAILED).

## 1. Containers
- `.fmf` editor data = **encrypted/compressed container** (VERIFIED: header `02 01 'afe.' 08 00 00 <len>`, entropy ≈ 8.0 on 9 files incl. 7 public mods copied to `research/mods_copy/`, no zlib stream found). Not decoded, and we do not try to defeat it. The only supported way in/out is the official Editor.
- `.dbc` (db changes/competitions container: header `'cbd.'`; `sicomps\comps.dbc` 1.7 MB) – same class. `.edt` = UTF-16 text scripts (VERIFIED earlier).
- Therefore competition *rules* (XML inside comps.dbc/FMF) can only be inspected/edited through the Editor's own **XML editor / Advanced Rules** panels, and exported (hypothesis: via the `<list id="files">` element that appears in newer db_changes exports, see s05_swap.xml tail: `files`, `description`, `author`, `XSvC`, `EdBr`, `EdDt`) → PENDING experiment E14.

## 2. Rule vocabulary found in editor.exe (DOCUMENTED — static strings, `research/editor_strings_rules.txt`, 2094 lines)
Element/identifier names used by the rules engine (snake_case = XML ids):
- Squad selection / registration: `squad_selection_rules`, `squad_selection_rules_changes`, `squad_selection_eligibility(_new)`, `squad_selection_transfer_rules`, `squad_selection_deadline_date(s)`, `squad_selection_teams`, `squad_selection_value`, `minimum_minutes_selection_rule`, `maximum_minutes_by_loan_player_selection_rule`, `previous_match_players_selection_rule`, `max_players_in_season_using_squad_selection_rule`, `max_players_in_transfer_window_using_squad_selection_rule`, `allow_registration_at_any_time(_within_window)`, `allow_squad_registration_on_saturday/sunday`, `b_clubs_dont_have_squad_registration`, `import_squad_registration_date_ranges`, `import_registered_teams`.
- Squad size: `min_squad_size`, `max_squad_size`, `recommended_squad_size`, `max_prelim_squad_size`, `squad_numbers_start_date_max_squad_size`, `max_mature_age_rookie_players_in_squad`.
- Foreign limits (counting scopes `_in_squad`, `_in_match_squad`, `_in_11`/`_in_starting_11`, `_on_bench`): `all_foreign_players_*`, `all_foreign_gks_in_squad`, `all_foreign_players_except_asian/chinese/southeast_asian/hk_macau_taipei/yugoslavian_*`, `…_and_chinese_naturalised_…`, `max_non_Canadian_players_in_squad_for_Canadian_teams`; UI strings "Maximum of N foreign or naturalised players in squad / match squad / playing 11".
- Home-grown / academy requirements: `homegrown_players_<a>_<b>_from_club|nation[_N_years]_[in_11|in_match_squad]`, `homegrown_players_from_club_or_nation`, `…_ignore_loans_from_club_in_squad`, `club_home_grown_15_21_players_are_always_selected`; tied to a nation's "home grown type" (error text: *team has homegrown type in squad selection eligibility rules but nation is not set to update this type*).
- Extra rule classes (C++ RTTI): `SQUAD_SELECTION_RULE`, `MAX_MATCHES_EXTRA_SQUAD_SELECTION_RULE`, `MAX_SALARY_CAP_WAGE_EXTRA_SQUAD_SELECTION_RULE`, `SQUAD_SELECTION_REGISTRATION_FEE_EXTRA_SQUAD_SELECTION_RULE`; Italian non-EU slot tables (`ITALIAN_SERIE_A_CLUB_NON_EU_*`), `NUMBER_OF_NON_EU_PLAYERS_SIGNED_FROM_ABROAD_PER_SEASON_INFO`, `MAX_TRANSFERS_IN_A_SEASON_USING_SQUAD_SELECTION_RULE_INFO` → **per-club, per-season counters exist in the DB layer** (HYPOTHESIS that they are only used by specific hard-coded rules).
- Competition structure: `swiss_system`, `import_stage_requirements`, `import_previous_stage_team_links`, `import_team_pool`, `import_qualified_teams`, `import_relegation_rules`, `import_qualification_rules`, `import_prize_money`, `import_season_windows`, `import_break_periods`, `import_league_fixtures`, `import_number_of_rounds_from_max_dates`, "Custom Match Plan"/Match Plan Rules (public: Romanian Cup fix, FMScout).
- Editor features seen as strings: "XML editor", "Find XML Files Using Field", "Changed/Unsaved XML Files", "Advanced Rules Field", `create_comps_dbc`, `check_in_comps_dbc`, `compress_xml_files`, `encrypt_xml_files`, `xml_file_to_replace`, "No space is allowed in the comp xml filename".

Interpretation (HYPOTHESIS): the *nationality / home-grown / squad-size / subs* rules are rule objects attached to **competitions and nations**, not to clubs. Per-club application would require either a competition containing only that club (not workable in a shared league) or per-team rule values; not found → fallback validator remains the plan.

## 3. Public sources (DOCUMENTED, nothing downloaded)
- Advanced Rules Editing (Daniel Evensen, 2024-04-20): Advanced Rules editor can change substitution rules and registration rules for any competition, and nation EU/work-permit rules ("put England back in the EU"); body is screenshots only.
- Forum thread on foreign-signing blocking: convert nation rules to *advanced*, edit fixture rules and transfer rules under competition rules; a Scotland "max 5 non-Scottish registered" example reportedly fails the editor's rules test (so unreliable).
- FMScout "Romanian Cup fixed" (26.02): Stage → League Settings → Match Plan Rules → Custom Match Plan; hard-coded plans can be disabled.
- SortitOutsi Swiss 36-team (6 matches) community builds exist; rounds 9–16 / 17–24 playoff stage is "very hard / nearly impossible" per commenters; avoid duplicate teams by listing the 3 European comps and ticking *ignore all teams*.
- Editor reportedly "does not test files" for some FM26 builds per one comment (unverified).

## 4. Tower of Icarus (item 7)
The FMScout download link `index.php?e=away&id=13499` redirects (HTTP 302) back to the article page → requires a browser session/login. I did **not** work around it. Status: file not available → PENDING; if you supply a legally obtained copy, analyse it in a separate folder via the editor.

## 5. Next experiment queue (each: export → change one thing → export → diff → generate → import → validate)
E14 Convert Finland to Advanced Rules; locate `files` list in export; baseline export.
E15 Change `max_squad_size` (or equivalent) by one → diff.
E16 Change foreign limit by one → diff.
E17 Change number of substitutes by one → diff.
E18 Home-grown requirement by one → diff.
E19 New cup (duplicate an existing cup, rename) → diff; E20 new division / swiss stage.
Each needs ~10–15 min of reliable GUI; run when the screen is free.
