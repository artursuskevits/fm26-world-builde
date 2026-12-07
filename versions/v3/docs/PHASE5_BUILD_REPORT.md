# Сборки на базе D6 (статическая проверка)

Test Rules и игровые тесты: **НЕ ЗАПУСКАЛИСЬ** ни для одной сборки. Файлы лежат локально в `research/exports_local/builds/` (производны от чужого мода, не публикуются).

| Сборка | Модули | Строк правил +/− | Новых проблем | Замечания |
|---|---|---|---|---|
| B0 | — | 0/0 | 0 | — |
| B1A | registration:A | 45/134 | 0 | не подтверждены типы: all_foreign_players_in_11, all_foreign_players_in_match_squad, all_foreign_players_in_squad, homegrown_players_from_club_in_11 |
| B1B | registration:B | 38/130 | 0 | не подтверждены типы: all_foreign_players_in_11 |
| B1C | registration:C | 28/135 | 0 | — |
| B1D | registration:D | 38/133 | 0 | не подтверждены типы: all_foreign_players_in_11, homegrown_players_from_nation; не поддержано: освобождение U21, лимит на поле |
| B2 | economy | 0/0 | 0 | экономика пропущена: нет одобренных выплат (файл равен B0) |
| B3 | calendar | 185/230 | 0 | — |
| B31 | calendar:B31 | 185/230 | 0 | — |
| B4test | club | 6/62 | 0 | тестовый клуб, свободные места проверить в редакторе |
| B5pre | registration:D, calendar:B31 | 217/301 | 0 | не подтверждены типы: all_foreign_players_in_11, homegrown_players_from_nation; не поддержано: освобождение U21, лимит на поле |

Проверка календаря B31 на 20 сезонов (арифметика, не движок): 0 ошибок; предупреждения о плотности, кубке в окнах сборных и еврокубковых неделях и стыках в окне сборных.
