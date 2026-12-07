> **Исторический документ.** Актуальны [HOME_TESTING_GUIDE](HOME_TESTING_GUIDE.md), [PHASE5_BUILD_REPORT](PHASE5_BUILD_REPORT.md) и тематические файлы ESTONIA_*.

# Phase 5 — Estonia Rebuild: план и состояние (2026-12-07)

Статусы: VERIFIED (проверено в редакторе/на данных), DOCUMENTED (официальный источник), HYPOTHESIS, UNSUPPORTED, PENDING, FAILED.

## Архитектура

Правила одной страны живут в одном наборе, поэтому модули — это преобразования одного базового XML, а результат — **один** XML, который редактор импортирует и сохраняет в FMF. Загрузка нескольких файлов правил для одной страны не проверялась (HYPOTHESIS, что конфликтует).

| Модуль | Файл | Состояние |
|---|---|---|
| estonia_base | `src/fm26wb/estonia/estonia_base.py` | загрузка, SHA-256, снятие отметок проверки |
| estonia_registration | `estonia_registration.py` | варианты A/B/C, не выбран |
| estonia_calendar | `estonia_calendar.py` | эксперимент осень–весна |
| estonia_economy | `estonia_economy.py` | применяет только утверждённую таблицу (сейчас пустая) |
| custom_club | `custom_club.py` | останавливается, пока параметры не заданы |
| pipeline + проверки | `build.py` | `configs/estonia.json` |

```powershell
py -3.14 -I src/fm26wb/estonia/build.py configs/estonia.json research/exports_local/builds/B3.xml --modules calendar
```

## Блокеры

1. Полной базы Эстонии от Timo не найдено (см. ESTONIA_BASE_AUDIT).
2. Импорт и Test Rules требуют разрешённой GUI-сессии редактора (PENDING).
3. Вариант регистрации, суммы, параметры клуба — решения пользователя.

## Дальше

1. Выбрать базу. 2. GUI-сессия: импорт B0, B1, B3 и Test Rules. 3. По результатам поправить календарь. 4. Параметры клуба → B4. 5. Утверждённая экономика → B2. 6. B5 и симуляции.

## Toolkit v3

Замороженная v2 не менялась. Для v3: исправление `db_changes` без `new_value` (`xmlmodel.py`, теперь с тестом), модули Estonia, `pdf_text.py`. 45 тестов проходят. Не закрыто: операция добавления команды в турнир, семантика `less_than`.
