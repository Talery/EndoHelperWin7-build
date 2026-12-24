# EndoHelper — актуальный план реформинга

Обновлено 24 декабря 2026 года.

## Оптимизация Compact

Цель — сократить ожидание при работе с журналом и документами, сохранить доступ к протоколу при сбое Word или LibreOffice и упростить сопровождение конструктора находок. Сохраняем Python 3.8, Tkinter, Windows 7 SP1 x86/x64, форматы профилей и шаблонов. Этап 4 выполнен. Для этапов 1–3 остаются замеры и проверки сборок на Windows.

### 1. Измерить задержки и воспроизвести сбои

- [ ] Зафиксировать версию сборки, разрядность, версии офисных приложений и набор учебных файлов. На одном ПК сравнить первый и повторные запуски до готовности окна, поиск в XLSX и ODS, подготовку полей, предпросмотр, формирование и открытие диалога печати. Отделить время ответа программы от ожидания действий пользователя.
- [ ] Для каждого сценария записать первый результат, медиану и диапазон пяти повторов в миллисекундах. Использовать имеющиеся отметки `[preview]` и `[print]`. В отчёт включать только технические показатели без данных пациентов, путей и содержимого полей.
- [x] Подменить движок в тесте и задержать ответ до явного сигнала. Проверить ввод текста, повторную команду, закрытие приложения и доставку запоздалого результата. Зафиксировать, что именно блокируется.

#### Предварительные замеры 23 декабря 2026 года

Рабочее дерево на базе `40ccb42` с локальными изменениями, версия модуля `2.1.6-compact-test15`. Linux x86_64, Python 3.11.2, Xvfb, openpyxl 3.0.9, ezodf 0.3.2, lxml 4.9.2. Все значения в миллисекундах.

| Сценарий | Первый | Медиана пяти повторов | Диапазон повторов |
|---|---:|---:|---:|
| Запуск до фокуса в поле номера | 924,6 | 683,0 | 601,7–1070,3 |
| XLSX, поиск | 45,07 | 0,37 | 0,29–0,52 |
| XLSX, подготовка полей | 47,83 | 0,50 | 0,44–0,77 |
| ODS, поиск | 38,16 | 38,51 | 32,37–40,15 |
| ODS, подготовка полей | 43,95 | 41,41 | 34,11–47,88 |

Запуск измерен от создания процесса до отображения активного поля с фокусом. Каждый процесс вызывает `create_app()` без проверки обновлений. Первый старт в изолированной копии со штатными текстами без профилей и байткода, следующие пять в той же копии.

`python -m scripts.benchmark_compact` создаёт для каждого сценария отдельный журнал из 200 одинаково заданных учебных записей. Измеряется вызов ядра без создания файлов и проверки результата. Подготовка полей включает чтение записи. Вывод документа в замер не входит.

В `python -m unittest tests.test_office_stall` задержка предпросмотра оставляет доступным ввод в виджеты Tk. Формирование, согласие, предпросмотр и печать заблокированы до ответа. При закрытии окно скрывается, поздний результат отбрасывается. Переход к принудительной очистке через 6 секунд проверен с подменой часов и очистки. Реальное время завершения COM неизвестно.

Следующий приоритет — этап 3, поскольку зависший предпросмотр блокирует следующие офисные задачи. Остаются замеры на Windows 7 с версиями Office, предпросмотром, формированием и открытием диалога печати.

**Результат** — таблица исходных замеров и воспроизводимый тест. При блокировке работы с протоколом сразу перейти к этапу 3. В остальных случаях начать с этапа 2. Сравнивать каждое ускорение с исходной сборкой по всему сценарию, включая первое обращение к журналу.

### 2. Проверить зависимости ядра, ускорить запуск и поиск в журнале

- [x] Устранить цикл импорта `profile_service → profile_service_paths → config → profile_store → profile_service`. Оба порядка загрузки проверяются в новых процессах. Тесты пакета сервисов восстанавливают исходные модули после проверки.
- [x] Закрепить тестом отсутствие прямых импортов Tkinter, UI и COM в `endohelper/core`. Проверить обработку находок, дубликаты, ручное соответствие столбцов и выбор журнала операции.
- [x] Проследить загрузку библиотек. Через `generator_runtime_rows` и `sheet_xlsx_openpyxl` интерфейс загружал `openpyxl` и `lxml.etree`. Теперь при выбранном XLSX или XLSM существующий поток поиска загружает библиотеку после подготовки текстов без открытия журнала. Для ODS и пустого источника эта задача не запускается.
- [ ] Проверить наличие зависимостей и первый поиск в обеих сборках PyInstaller на Windows 7.
- [x] Проверить открытия документов и проходы по строкам. Для ODS использовать один документ в пределах вызова `lookup_study_row`, включая вызов из `prepare_word_fields`. При следующем запросе читать файл заново.

**Готово**, когда тесты ядра проходят без GUI и COM, поиск и формирование выбирают одну запись, а после замены файла или смены листа программа читает актуальные данные. Сравнить суммарное время от запуска до первого результата и время повторного поиска. Оставить только изменения с воспроизводимым выигрышем.

#### Запуск с настроенным XLSX, 24 декабря 2026 года

Linux x86_64, Python 3.11.2, Tk/Xvfb, openpyxl 3.0.9. Сравнение с копией рабочего дерева до правок этапа 2 на базе `1cca319`. Для каждой серии использованы две изолированные копии с одинаковым учебным XLSX на 200 строк. Версии запускались по очереди в новых процессах. После фокуса в поле номера поиск сразу передавался штатному фоновому потоку. Время в миллисекундах от начала скрипта до доставки проверенной записи в Tk, без ожидания ввода и проверки обновлений.

| Серия | Первый до → после | Медиана пяти повторов до → после | Диапазон до | Диапазон после |
|---|---:|---:|---:|---:|
| 1 | 810 → 641 | 609 → 476 | 540–656 | 441–513 |
| 2 | 931 → 729 | 601 → 433 | 556–618 | 407–489 |
| 3 | 1023 → 667 | 569 → 421 | 551–600 | 401–521 |

Медиана времени от отправки поиска до результата составила 30–33 мс до изменения и 31–32 мс после. При выборе Excel уже после запуска импорт выполняется при первом открытии. Результаты для собранных EXE предстоит измерить отдельно.

#### Чтение ODS, 24 декабря 2026 года

На каждом из 12 запросов `python -m scripts.benchmark_compact` к ODS теперь приходится одно открытие документа вместо двух. По умолчанию движок один раз обходит строки листа, затем ядро проверяет ключи полученных словарей и ищет номер с контролем дубликатов. При частичной привязке ячеек число открытий сократилось с трёх до одного, движок проверяет столбец номера до конца листа. Для XLSX в тех же двух сценариях по шесть вызовов потребовали всего двух загрузок книг, по одной на каждый учебный файл. При первом обращении читается лист и строится индекс по номеру.

Сравнение с рабочим деревом на базе `85e8227`, Linux x86_64, Python 3.11.2, ezodf 0.3.2, 200 учебных строк. В таблице приведены медианы пяти повторов после первого вызова в каждой из трёх серий, в миллисекундах. Для ручной привязки использованы B2 для номера и C2 для аппарата.

| Запрос | До | После |
|---|---|---|
| Поиск | 29,0 / 34,5 / 32,0 | 21,6 / 28,4 / 20,0 |
| Подготовка полей | 30,5 / 34,1 / 29,4 | 21,4 / 25,5 / 22,1 |
| Поиск с привязкой | 26,4 / 30,8 / 25,0 | 8,3 / 9,1 / 8,8 |
| Подготовка полей с привязкой | 28,3 / 23,8 / 25,1 | 8,5 / 9,7 / 8,6 |

Тесты с ezodf и резервным чтением через стандартную библиотеку проверяют число открытий, дубли, смену и отсутствие листа, замену содержимого с сохранением размера и времени изменения.

### 3. Обеспечить восстановление после зависания Office

- [x] Проверить границы существующей защиты в `ui/background_worker.py`, `ui/app_lifecycle.py` и `engines/word_com_runtime_helpers.py`. Таймаут вызова Quit не ограничивает открытие и заполнение документа.
- [ ] Если зависший вызов блокирует следующие задачи, испытать отдельный процесс Python сначала для предпросмотра Word. Передавать данные в памяти, связывать ответ с конкретным запросом. При таймауте сообщать о сбое, сохранять введённый текст и игнорировать поздний ответ. Не завершать пользовательские сеансы Office.
- [ ] После проверки пилота по отдельности проверить формирование, печать, согласие и вызовы Writer для ODT. Открытый диалог печати может ждать пользователя. При неизвестном результате исключить автоматическую повторную печать или запись документа. Сохранить прежний способ запуска до проверки на обеих разрядностях.

**Готово**, когда после искусственного сбоя можно продолжить редактирование и запустить следующую задачу, открытые документы с правками остаются на месте, предпросмотр и печать не оставляют заполненных временных копий.

Пилот `word_preview_process` выключен по умолчанию. На Linux с Tk и подменой Word проверены ввод во время зависания, восстановление кнопок по таймауту, повторный запрос в новом процессе и завершение обоих процессов. На Windows 7 SP1 x86 и x64 осталось проверить запуск из EXE без второго окна приложения, работу с DOCX и DOTX, сохранность правок в ранее открытых документах и очистку временных копий. Для проверки использовать учебные данные.

### 4. Упростить конструктор находок и проверку изменений

- [x] Зафиксировать тестами создание, копирование и переименование формы, правку полей, предпросмотр, отмену и повторное открытие после сохранения. Проверить пользовательские формы и автоматическую норму гастроскопии.
- [x] Вынести подбор ключа поля, разбор вариантов и подготовку примера в `core/finding_builder_rules.py`. Сохранить общую проверку форм и параметров.
- [x] Испытать Ruff и mypy только на изменённых модулях с учётом Python 3.8. Состав поставки оставить прежним.

24 декабря 2026 года, Linux, Python 3.11.2. Пять проверок правил прошли без Tk, девять оконных тестов прошли под Xvfb. На рабочем наборе из 29 форм гастроскопии оба текста предпросмотра совпали с результатом до переноса. Правка подписи больше не разделяет вариант с точкой с запятой, копирование не дописывает отсутствующие необязательные тексты. Миграция не требуется.

Ruff 0.11.12 (`--target-version py38`) прошёл сразу. mypy 1.14.1 (`--python-version 3.8 --explicit-package-bases --follow-imports=silent --check-untyped-defs`) указал на тип пути и владельца окна. Остальные замечания касались вывода типов для кнопок, обработчика и списков в тестах. После уточнений все пять файлов проходят обе проверки без подавления ошибок. Инструменты испытаны отдельно от зависимостей проекта.

### Проверки по этапам

Запускать из корня проекта в окружении разработки. Для оконных тестов нужен доступный экран.

| Этап | Команда |
|---|---|
| 1 и 3. Фоновые задачи и документы | `python -m unittest tests.test_benchmark_compact tests.test_office_stall tests.test_word_preview_process tests.test_word_preview_pilot tests.test_ui_background_worker tests.test_app_lifecycle tests.test_word_com_helpers tests.test_word_engine tests.test_odt_engine` |
| 2. Импорты и журналы | `python -m unittest tests.test_services_package tests.test_profile_bundle_service tests.test_core_imports tests.test_app_lifecycle tests.test_engine_registry tests.test_generator tests.test_journal_columns tests.test_sheet_xlsx_engine tests.test_sheet_ods_engine tests.test_ods_lookup tests.test_operation_table_sources_service` |
| 4. Конструктор | `python -m unittest tests.test_finding_builder_rules tests.test_finding_builder tests.test_finding_forms tests.test_finding_windows tests.test_finding_hit tests.test_gastro_profile` |

Перед выпуском пройти `python -m unittest discover -s tests` и [ручные проверки](manual_smoke_phase4.md) на Windows 7 SP1 x86 и x64. Сверить результаты на одинаковых учебных журналах и шаблонах. Отдельно проверить отмену печати, закрытие при сбое и сохранность открытых документов.

## 1. Состояние на 8 марта 2026 года

### Завершено (ключевые блоки)
1. Переход на композицию контроллеров (`actions/menu/state`) и lifecycle-оркестрацию.
2. Выделение UI-подсистем (`protocol_assets`, `protocol_runtime`, `protocol_sections`, `protocol_modules_editor`, `conclusion_dragdrop`).
3. Feature flags и обновлённая профилевая модель.
4. Bundle-подсистема с split на `bundle_export/import/diff`.
5. Atomic persistence (`config/atomic_io.py`) и расширение тестов.
6. UX-полировка:
   - tooltips,
   - split-pane лог/протокол,
   - подпись пациента по №,
   - переключение профиля прямо в редакторе.
7. Последние hotfix/улучшения UI:
   - open-table кнопка у `№ исследования`,
   - индикатор занятости перенесён в блок `Режим` и сделан spinner-ом,
   - поддержка `0` модулей в разделе,
   - скрытие `Доп. находок` по секции при отсутствии модулей,
   - фиксы видимости строки `База`,
   - раскладка `Доп. находок` по 5 пунктов в колонку,
   - ручной порядок модулей (`↑/↓`) с переносом порядка в основной UI,
   - безопасное восстановление `window_geometry` (окно не уходит за экран),
   - защита ручного текста секций/заключения от автозатирания при смене модулей,
   - компактный layout под 1280x1024 для раскрытых секций,
   - `База` всегда рендерится выше текстового поля,
   - выбор `Базы по умолчанию` в редакторе шаблонов (с сохранением в `defaults.json`),
   - удалена очистка лога из UI (кнопка и пункт контекстного меню).

### Baseline качества
- Unit tests: `python -m unittest discover -s tests`
- Последний прогон: `Ran 374 tests`, `OK` (03.03.2026).
- После частичной консолидации import fan-out: `Ran 444 tests`, `OK` (06.03.2026).
- После второй волны hotspot-консолидации и structural guard-тестов: `Ran 450 tests`, `OK` (07.03.2026).
- После split `protocol_controller` на orchestration + findings-mixin: `Ran 451 tests`, `OK` (07.03.2026).
- После split `protocol_service` на facade + runtime helper и `bundle_common` на facade + support helper: `Ran 453 tests`, `OK` (08.03.2026).
- После дополнительной декомпозиции `protocol_controller_findings` на focused mixin-слои: `Ran 455 tests`, `OK` (08.03.2026).
- После split `generator.py` на facade + runtime helper: `Ran 456 tests`, `OK` (08.03.2026).
- После доразбиения `app_actions_generation_internal.py` на `mode/prepare/sync` mixin-слои: `Ran 460 tests`, `OK` (08.03.2026).
- После split `sheet_ods.py` на engine facade + stdlib fallback helper: `Ran 461 tests`, `OK` (08.03.2026).
- После split `protocol_service_runtime.py` на `common/modules/conclusion` helper-слои: `Ran 462 tests`, `OK` (08.03.2026).
- После split `bundle_common_support.py` на `core/diff/import` helper-слои: `Ran 463 tests`, `OK` (08.03.2026).
- После split `protocol_controller_findings_chunks.py` на `base/markers` helper-слои: `Ran 465 tests`, `OK` (08.03.2026).
- После split `windows_settings_hub_view.py` на shell-фасад и `windows_settings_hub_view_tabs.py`: `Ran 465 tests`, `OK` (08.03.2026).
- После split `template_word_com_placeholders.py` на compatibility facade и `template_word_com_engine_runtime.py`: `Ran 466 tests`, `OK` (08.03.2026).
- После split `bundle_common.py` на facade + `export/preview/import` runtime-слои: `Ran 467 tests`, `OK` (08.03.2026).
- После split `app_ui_operation_controls.py` на facade + `visibility/base` mixin-слои: `Ran 467 tests`, `OK` (08.03.2026).
- После split `generator_runtime.py` на `cells/rows/prepare` helper-слои: `Ran 469 tests`, `OK` (08.03.2026).
- После split `protocol_runtime.py` на facade + `manual/conclusion` mixin-слои: `Ran 472 tests`, `OK` (12.03.2026).
- После split `generation_service.py` на facade + runtime helper-слой: `Ran 473 tests`, `OK` (12.03.2026).
- После split `windows_settings_hub_state.py` на facade + `values/operation` helper-слои: `Ran 475 tests`, `OK` (12.03.2026).
- После split `app_ui_protocol_panel.py` на facade + `base/view` mixin-слои: `Ran 477 tests`, `OK` (12.03.2026).
- После split `operation_service.py` на facade + runtime helper-слой: `Ran 478 tests`, `OK` (12.03.2026).
- После split `app_ui_controls.py` на facade + `run_panel/header` helper-слои: `Ran 480 tests`, `OK` (12.03.2026).
- После split `protocol_controller_findings_chunks_markers.py` на facade + `codec/runtime` helper-слои: `Ran 482 tests`, `OK` (12.03.2026).
- После split `profile_service.py` на facade + `specs/paths` helper-слои: `Ran 483 tests`, `OK` (12.03.2026).
- После trim `templates_tab.py` до thin shell + `templates_tab_runtime.py`: `Ran 483 tests`, `OK` (12.03.2026).
- После split `modules_tab_state.py` на facade + `patches/modules` helper-слои: `Ran 485 tests`, `OK` (12.03.2026).
- После удаления legacy `modules_tab_*` shard-файлов, уже выведенных из активного import graph: `Ran 485 tests`, `OK` (12.03.2026).
- После split `app_state_runtime.py` на facade + `apply/switch` helper-слои: `Ran 488 tests`, `OK` (12.03.2026).
- После split `app_state_init.py` на facade + `vars/runtime` helper-слои: `Ran 491 tests`, `OK` (12.03.2026).
- После split `app_state_profile_meta.py` на facade + `geometry/sections` helper-слои: `Ran 493 tests`, `OK` (12.03.2026).
- После split `app_state_storage.py` на facade + `migrate/paths` helper-слои: `Ran 496 tests`, `OK` (12.03.2026).
- После split `protocol_editor_profile.py` на facade + `resolve/switch` helper-слои: `Ran 498 tests`, `OK` (12.03.2026).
- После split `protocol_editor_preview.py` на facade + `sources/render` helper-слои: `Ran 500 tests`, `OK` (12.03.2026).
- После split `app_actions_generation.py` на facade + `generate/preview` orchestration helper-слои: `Ran 505 tests`, `OK` (12.03.2026).
- После split `protocol_controller_findings_replacements.py` на facade + `diff/apply` helper-слои: `Ran 508 tests`, `OK` (12.03.2026).
- После split `windows_settings_hub_state_operation.py` на facade + `list/edit` helper-слои: `Ran 508 tests`, `OK` (12.03.2026).
- После split `app.py` на composition-root + bridge mixin-цепочку `actions/menu/state`: `Ran 512 tests`, `OK` (12.03.2026).

Safe-hotspot цикл `agent/chore-refactor-import-fanout` завершён по согласованной границе:
- `modules_tab_state.py` не дробился дальше в этом цикле;
- legacy `modules_tab_*` shard-файлы не удалялись;
- baseline после финального этапа остался `Ran 483 tests`, `OK`.

После закрытия safe-hotspot цикла стартовал следующий, более рискованный слой cleanup:
- `modules_tab_state.py` теперь тоже ужат до facade;
- legacy `modules_tab_*` shard-файлы после этого отдельным шагом удалены из репозитория;
- `app_state_runtime.py` теперь тоже ужат до facade;
- `app_state_init.py` теперь тоже ужат до facade;
- `app_state_profile_meta.py` теперь тоже ужат до facade;
- `app_state_storage.py` теперь тоже ужат до facade;
- `protocol_editor_profile.py` теперь тоже ужат до facade;
- `protocol_editor_preview.py` теперь тоже ужат до facade;
- новый baseline после этого этапа: `Ran 512 tests`, `OK`.

## 2. Что осталось до “release-ready”

Release-ready этап закрыт 2 марта 2026:
1. Пройден ручной smoke checklist по `manual_smoke_phase4.md` на 3 профилях.
2. Закрыты выявленные регрессии UI/генерации.
3. Выполнен финальный прогон unit tests (`Ran 370 tests`, `OK`).
4. Сделан release commit и merge `test -> main` с публикацией в `origin/main` и `origin/test`.

### Фаза B — документация и эксплуатация
1. Поддерживать единый источник инструкций в `README.md`.
2. Держать `manual_smoke_phase4.md` синхронным с реальным UI.
3. После каждого заметного UX-изменения обновлять changelog-блок в roadmap.

### Фаза C — техдолг (по приоритету)
1. Декомпозиция `template_word_com_placeholders.py` — выполнено (этап C.1, вынесены helper-модули `word_com_*`).
2. Дальнейшая чистка error-handling (сокращение широких `except Exception`) — выполнено для Word COM engine (этап C.2: типизированные COM-exception группы и сокращение broad catches).
3. Поэтапное упрощение крупных UI-модулей — выполнено в текущем цикле C.3:
   - `modules_tab` / `templates_tab` / секции `app_menu`,
   - split `text_shortcuts` из `app_utils`,
   - split `app_actions_generation` на публичный и internal слои,
   - split settings-save логики `app_menu` в `app_menu_settings.py`,
   - split settings-hub логики `app_menu` в `app_menu_settings_hub.py`,
   - split menu-actions логики `app_menu` в `app_menu_actions.py`,
   - split base-sections логики `app_menu` в `app_menu_base_sections.py`,
   - split hotkeys логики `app_menu` в `app_menu_hotkeys.py`,
   - split compatibility-wrapper логики `app_menu` в `app_menu_compat.py`,
   - split profile/meta логики `app_state` в `app_state_profile_meta.py`,
   - split storage/migration логики `app_state` в `app_state_storage.py`,
   - split runtime/profile-switch логики `app_state` в `app_state_runtime.py`,
   - split init-state логики `app_state` в `app_state_init.py`,
   - split `app_menu_bundle` на `app_menu_bundle_replacements.py` и `app_menu_bundle_transfer.py`,
   - split `app_menu_pickers` на `app_menu_pickers_basic.py` и `app_menu_pickers_selectors.py`,
   - split profile/switch логики `protocol_editor` в `protocol_editor_profile.py`,
   - split hotkeys логики `protocol_editor` в `protocol_editor_hotkeys.py`,
   - split hints логики `protocol_editor` в `protocol_editor_hints.py`,
   - split live-preview логики `protocol_editor` в `protocol_editor_preview.py`,
   - split display/FIO логики `app_utils` в `app_utils_display.py`,
   - split helper-логики `protocol_modules_editor` в `protocol_modules_editor_helpers.py`,
   - split insert-логики `protocol_modules_editor` в `protocol_modules_editor_insert.py`,
   - split `ToolTip` из `app_utils` в `app_utils_tooltip.py`,
   - split path/open логики `app_utils` в `app_utils_paths.py`,
   - split render-логики `protocol_modules_editor` в `protocol_modules_editor_render.py` (фасадный `protocol_modules_editor.py`),
   - split `ensure_protocol_texts_near_exe` из `app_utils` в `app_utils_protocol_texts.py`,
   - split `setup_file_logger` из `app_utils` в `app_utils_logging.py`,
   - split table-headers helper-логики `app_utils` в `app_utils_headers.py`,
   - split вычислительной dragdrop-логики `conclusion_dragdrop` в `conclusion_dragdrop_math.py`,
   - split visual-helper слоя `conclusion_dragdrop` в `conclusion_dragdrop_visual.py` (через inheritance-фасад),
   - split event/offset слоя `conclusion_dragdrop` в `conclusion_dragdrop_events.py` (фасадный `conclusion_dragdrop.py`),
   - split offset/index/context helper-слоя в `conclusion_dragdrop_offsets.py`,
   - split widget-bind слоя `text_shortcuts` в `text_shortcuts_bind.py`,
   - split install/class-bind слоя `text_shortcuts` в `text_shortcuts_install.py`,
   - split cache/request-key helper-слоя `app_actions_lookup` в `app_actions_lookup_cache.py`,
   - split suggestions helper-слоя `app_actions_lookup` в `app_actions_lookup_suggestions.py`,
   - split caption helper-слоя `app_actions_lookup` в `app_actions_lookup_caption.py`,
   - split refresh helper-слоя `app_actions_lookup` в `app_actions_lookup_refresh.py`,
   - split section-visibility/scroll helper-слоя `app_ui_profiles` в `app_ui_profiles_sections.py`,
   - split spinner-слоя `app_ui_profiles` в `app_ui_profiles_spinner.py`,
   - split refresh helper-слоя `app_ui_profiles` в `app_ui_profiles_refresh.py`,
   - split panel builder-слоя `app_ui_profiles` в `app_ui_profiles_panel.py`,
   - split file/json helper-слоя `protocol_editor_snapshots` в `protocol_editor_snapshots_files.py`,
   - split capture helper-слоя `protocol_editor_snapshots` в `protocol_editor_snapshots_capture.py`,
   - split row/filter helper-слоя `windows_import_preview` в `windows_import_preview_rows.py`,
   - split shortcut helper-слоя `windows_replacements` в `windows_replacements_shortcuts.py`,
   - split path-picker helper-слоя `windows_settings_hub_logic` в `windows_settings_hub_paths.py`,
   - split search/focus helper-слоя `windows_settings_hub_logic` в `windows_settings_hub_search.py`,
   - split validation helper-слоя `windows_settings_hub_logic` в `windows_settings_hub_validation.py`,
   - split action/modal helper-слоя `windows_settings_hub_logic` в `windows_settings_hub_actions.py`,
   - split state/apply helper-слоя `windows_settings_hub_logic` в `windows_settings_hub_state.py`,
   - split view/render helper-слоя `windows_import_preview` в `windows_import_preview_view.py`,
   - split action/modal helper-слоя `windows_import_preview` в `windows_import_preview_actions.py`,
   - split store/helper-слоя `windows_replacements` в `windows_replacements_store.py`,
   - split edit-action helper-слоя `windows_replacements` в `windows_replacements_actions.py`,
   - split view helper-слоя `windows_replacements` в `windows_replacements_view.py`,
   - split UI-builder helper-слоя `windows_import_preview` в `windows_import_preview_ui.py`,
   - split scroll/mousewheel helper-слоя `windows_settings_hub` в `windows_settings_hub_scroll.py`,
   - split value-normalize helper-слоя `windows_settings_hub` в `windows_settings_hub_normalize.py`,
   - split UI-builder helper-слоя `windows_settings_hub` в `windows_settings_hub_view.py`,
   - split UI-builder helper-слоя `editors/defaults_tab` в `editors/defaults_tab_view.py`,
   - split section/options helper-слоя `editors/defaults_tab` в `editors/defaults_tab_helpers.py`,
   - split state/action helper-слоя `editors/defaults_tab` в `editors/defaults_tab_state.py`,
   - split inline-edit helper-слоя `editors/defaults_tab` в `editors/defaults_tab_edit.py`,
   - split UI-builder helper-слоя `editors/replacements_tab` в `editors/replacements_tab_view.py`,
   - split state/store helper-слоя `editors/replacements_tab` в `editors/replacements_tab_state.py`,
   - split edit-action helper-слоя `editors/replacements_tab` в `editors/replacements_tab_actions.py`,
   - split path/name helper-слоя `editors/replacements_tab` в `editors/replacements_tab_paths.py`,
   - split UI-texts слоя `editors/defaults_tab` в `editors/defaults_tab_texts.py`,
   - split UI-texts/category-titles слоя `editors/replacements_tab` в `editors/replacements_tab_texts.py`,
   - split UI-builder helper-слоя `editors/modules_tab` в `editors/modules_tab_view.py`,
   - split load/save helper-слоя `editors/modules_tab` в `editors/modules_tab_storage.py`,
   - split UI-texts слоя `editors/modules_tab` в `editors/modules_tab_texts.py`,
   - split list-selection helper-слоя `editors/modules_tab` в `editors/modules_tab_list.py`,
   - split vars/file-change helper-слоя `editors/modules_tab` в `editors/modules_tab_vars.py`,
   - split patch-form helper-слоя `editors/modules_tab` в `editors/modules_tab_patches.py`,
   - split draft/select/form-reset helper-слоя `editors/modules_tab` в `editors/modules_tab_drafts.py`,
   - split module-actions helper-слоя `editors/modules_tab` в `editors/modules_tab_modules.py`,
   - split current-state helper-слоя `editors/modules_tab` в `editors/modules_tab_current.py`,
   - split UI-builder helper-слоя `editors/templates_tab` в `editors/templates_tab_view.py`,
   - split scheduler helper-слоя `app_actions_lookup` в `app_actions_lookup_scheduler.py`.
   - в марте 2026 часть чрезмерного split-рефакторинга частично свернута:
     - общие helpers editor tabs собраны в `editors/tab_common.py`,
     - state/action слой `TemplatesTab` сконсолидирован в `editors/templates_tab_state.py`,
     - активный runtime/import path `ModulesTab` сконсолидирован в `editors/modules_tab_state.py`,
     - list/detail state/action слой `OperationBasesTab` вынесен в `editors/operation_bases_tab_state.py`,
     - пакет `core/services` переведен на lazy compatibility facade,
     - `word_com_ui_print_helpers.py` упрощен через `_safe_word_get/_safe_word_set` и typed `_WordUiState`.
     - operation-specific логика `app_ui_controls.py` вынесена в `app_ui_operation_controls.py`,
     - `UILoggerMixin` переведен на делегирование в `AppLogService`, а `EndoHelperApp` освобожден от дублирующих log-методов,
     - `protocol_controller.py` сокращен до orchestration-фасада, а merge/findings helper-слой вынесен в `protocol_controller_findings.py`,
     - `protocol_controller_findings.py` дополнительно сокращен до bridge-mixin, а chunk/replacement helper-логика вынесена в `protocol_controller_findings_chunks.py` и `protocol_controller_findings_replacements.py`,
     - `protocol_controller_findings_chunks.py` дополнительно сокращен до compatibility facade, а chunk split/merge/remove и marker encode/revert helper-логика вынесена в `protocol_controller_findings_chunks_base.py` и `protocol_controller_findings_chunks_markers.py`,
     - `generator.py` сокращен до совместимого facade, а mapping/row-resolution helper-логика вынесена в `generator_runtime.py`,
     - `app_actions_generation_internal.py` сокращен до compatibility facade, а mode/prepare/sync helper-логика вынесена в `app_actions_generation_mode.py`, `app_actions_generation_prepare.py` и `app_actions_generation_sync.py`,
     - `app_actions_generation.py` дополнительно сокращен до compatibility facade, а public orchestration `generate/generate_batch` и `preview/print_last` вынесена в `app_actions_generation_generate.py` и `app_actions_generation_preview.py`,
     - `sheet_ods.py` сокращен до engine-facade, а stdlib fallback parser/helper-логика вынесена в `sheet_ods_stdlib.py`,
     - `protocol_service.py` сокращен до patchable facade, а pure-helper слой вынесен в `protocol_service_runtime.py`,
     - `protocol_service_runtime.py` дополнительно сокращен до compatibility facade, а helper-логика разложена по `protocol_service_runtime_common.py`, `protocol_service_runtime_modules.py`, `protocol_service_runtime_conclusion.py`,
     - `bundle_common.py` сокращен до facade с monkeypatch hooks, а path/manifest/diff/import helpers вынесены в `bundle_common_support.py`,
     - `bundle_common_support.py` дополнительно сокращен до compatibility facade, а helper-логика разложена по `bundle_common_support_core.py`, `bundle_common_support_diff.py`, `bundle_common_support_import.py`,
     - `windows_settings_hub_view.py` сокращен до shell/scroll/path-row фасада, а tab-builder логика вынесена в `windows_settings_hub_view_tabs.py`,
     - `template_word_com_placeholders.py` сокращен до compatibility facade с alias-экспортом helper-имен, а runtime-методы `WordComPlaceholderEngine` вынесены в `template_word_com_engine_runtime.py`,
     - `bundle_common.py` сокращен до facade с dataclass/patch-hook слоем, а export/preview/import runtime-логика вынесена в `bundle_common_export_runtime.py`, `bundle_common_preview_runtime.py`, `bundle_common_import_runtime.py`,
     - `app_ui_operation_controls.py` сокращен до compatibility facade, а operation state/text helpers и visibility-логика разложены по `app_ui_operation_controls_base.py` и `app_ui_operation_controls_visibility.py`,
     - `generator_runtime.py` сокращен до helper-facade, а column/cell, row-resolution и prepare/field-building логика разложена по `generator_runtime_cells.py`, `generator_runtime_rows.py`, `generator_runtime_prepare.py`,
     - `protocol_runtime.py` сокращен до compatibility facade, а manual-override и conclusion/runtime helper-логика разложена по `protocol_runtime_manual.py` и `protocol_runtime_conclusion.py`,
     - `generation_service.py` сокращен до facade с patchable alias-слоем, а service helper-логика вынесена в `generation_service_runtime.py`,
     - `windows_settings_hub_state.py` сокращен до compatibility facade, а form-state/apply и operation-source helper-логика разложена по `windows_settings_hub_state_values.py` и `windows_settings_hub_state_operation.py`,
     - `windows_settings_hub_state_operation.py` дополнительно сокращен до compatibility facade, а list/select и edit/default/column-mapping helper-логика разложена по `windows_settings_hub_state_operation_list.py` и `windows_settings_hub_state_operation_edit.py`,
     - `protocol_controller_findings_replacements.py` сокращен до compatibility facade, а diff/apply helper-логика разложена по `protocol_controller_findings_replacements_diff.py` и `protocol_controller_findings_replacements_apply.py`,
     - `app_ui_protocol_panel.py` сокращен до compatibility facade, а helper/runtime и UI-builder логика разложена по `app_ui_protocol_panel_base.py` и `app_ui_protocol_panel_view.py`,
     - `app.py` сокращен до composition-root/lifecycle фасада, а delegate bridge-логика `actions/menu/state` вынесена в `app_actions_bridge.py`, `app_menu_bridge.py` и `app_state_bridge.py`,
     - `operation_service.py` сокращен до facade, а operation bases/time/field-building helper-логика вынесена в `operation_service_runtime.py`,
     - `app_ui_controls.py` сокращен до compatibility facade, а run-panel/header helper-логика вынесена в `app_ui_controls_run_panel.py` и `app_ui_controls_header.py`,
     - `protocol_controller_findings_chunks_markers.py` сокращен до compatibility facade, а marker codec и runtime helper-логика разложена по `protocol_controller_findings_chunks_markers_codec.py` и `protocol_controller_findings_chunks_markers_runtime.py`,
     - добавлены structural guard-тесты против возврата import fan-out и eager service imports.
4. Дальше — мониторинг динамики и точечный вход в C.3 при новом росте сложности.

## 3. Правила упрощения UI из предыдущего цикла
1. Мониторить динамику крупных UI-модулей и входить в Фазу C.3 только при подтверждённом росте сложности; при чрезмерном fan-out допускать обратную консолидацию runtime-слоя.
2. Для кандидатов на упрощение фиксировать метрики (размер модуля, связность, import fan-out, болевые точки сопровождения).
3. Выполнять упрощение итеративно малыми коммитами с обязательным полным прогоном тестов.
4. Синхронизировать `README.md`/`manual_smoke_phase4.md` при каждом заметном UX-изменении.

## 4. Правило ведения этого файла
1. Без дублей архитектуры/техописаний (это в `DOCUMENTATION.md`).
2. Только статус, backlog и следующая очередь работ.
3. Обновлять датой и фактами после каждого завершённого этапа.
