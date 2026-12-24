# EndoHelper — техническая документация

Актуализировано 18 декабря 2026 года.

## Тестовая ветка компактного интерфейса

Ветка `agent/feat-compact-workspace` построена на 2.1.6. Точка входа `gui.py` изолирует очередь обновлений собранного EXE в папке `compact-test-updates`. Для классической разметки перед запуском задайте `ENDOHELPER_CLASSIC=1`.

`ui/compact_workspace.py` собирает форму с кнопками в строке номера исследования. В компактном режиме при загрузке профиля флаг auto_conclusion всегда включён. Защита ручной правки и отдельный режим операции сохранены. `ui/compact_editor.py` разделяет области текстовыми метками Tk. Адаптеры SectionText возвращают только содержимое каждого поля без заголовков. Метки формируются до загрузки текста профиля. При автоматической перезаписи история редактора очищается. `ui/compact_findings.py` использует определения модулей активного профиля и штатные обработчики. Форма операции остаётся отдельной.

### TEST 17. Профиль гастроскопии «Дефолт»

Формы желудка и двенадцатиперстной кишки подставляются на место `NORM_MUCOSA` или `NORM_STUMP`. Для эритематозной гастропатии используются также `NORM_BODY` и `NORM_ANTRUM`. Если предложение изменено вручную, ориентиром служит привратник или большой дуоденальный сосочек. Обычный модуль «ДГР» меняет только `NORM_CONTENT`.

Правила `grading` для `kimura` и `erosions` подставляют в `[grade]` тип атрофии и характер поражения соответственно. Анатомические ориентиры соответствуют разделу Kimura–Takemoto в `website/atlas.json`. Модуль `core/gastro_findings.py` связывает варианты полей с шаблонами `[spread]`, `[site_genitive]`, `[defect]` и `[ulcer]`. Ранние сборки не поддерживают эти правила.

### TEST 16. Профиль гастроскопии

Форма в `finding_forms.json` может задавать `omit_norm` со списком ключей вида `NORM_…`. В `defaults.json` этим ключам соответствуют целые предложения из шаблона отдела. При сборке текста `ui/finding_forms_bridge.py` заменяет целые фразы нормы в пищеводе. ВРВП занимают место `NORM_LUMEN`, обе формы эзофагита — `NORM_MUCOSA`, ГПОД — `NORM_JUNCTION`. Если врач изменил исходную фразу и точного совпадения нет, описание добавляется в конец. Та же обработка используется при поиске записи по позиции и при синхронизации с ручным текстом.

Необязательное правило `grading` в `core/finding_forms.py` вычисляет `[grade]` по длине `mm` и списку `extent` для `la`. Для `varices` диаметр задаётся в `cm` и перед расчётом переводится в миллиметры. Поддерживаются прежние формы с `mm` и исходные варианты `extent`. Границы II степени включают 5 и 10 мм. Введённые поля хранятся в текущем сеансе. Старые формы без этих ключей работают как прежде. TEST 15 отклоняет новые ключи, поэтому архивы профилей распространяются отдельно.

### TEST 14. Классификации

`core/classifications.py` добавляет отдельное хранилище `classifications.json` (версия 1, `profiles → профиль → отдел → имя`) в папке текстов профиля. Определения используют те же поля и действия, что параметры исследования, но значения хранятся в `module_params[отдел]["__classifications__"]` и не пересекаются с `__exam__`. Рендер и проверка переиспользуют `core/exam_parameters.py`, поэтому новые классификации создаются универсальным конструктором без правки кода.

`ui/exam_controls.py` и `ui/compact_findings.py` показывают кнопку «Классификации» и диалог конструктора. `ui/protocol_sections.py` применяет выбранные классификации к тексту отдела, `ui/protocol_runtime_conclusion.py` добавляет их заключения. При загрузке битый файл не блокирует профиль: выводится предупреждение.

Контекстное меню в `ui/compact_workspace.py` получает событие открытия из `ui/text_shortcuts_install.py` и добавляет действие «Изменить находку…» по позиции курсора, включая эрозии и другие модули с параметрами. Двойной щелчок остаётся прежним.

### TEST 13. Данные пациента

При запуске до загрузки профиля `core/compact_drafts.py` проверяет каталог `%LOCALAPPDATA%/EndoHelper/compact-drafts/<хеш каталога установки>`. Удаляются файлы старого формата с именем из 64 шестнадцатеричных цифр и расширением .ehdraft, а также незавершённые tmp-файлы прежнего хранилища. Расшифровка не нужна. Функция удаляет только поле `last_study_no` из существующих настроек профиля и его прежнего файла. Повторный запуск безопасен. Номер также отбрасывается при чтении, записи, импорте и экспорте.

`ui/draft_session.py` сверяет источник, номер, ФИО и дату рождения в памяти. Сброс очищает историю отмены. Нет таймера записи или восстановления с диска. Файловый журнал принимает только разрешённые технические сообщения и место вызова. Экспорт текста экранного журнала в файл удалён.

`template_odt_placeholders.py` формирует ODT в BytesIO и передаёт поток в Writer через COM и UNO. При ошибке открытия запись на диск исключена. Файловый вывод остаётся в явной команде формирования. Пользовательские шаблоны, пути в настройках, старые файлы в других установках и данные сторонних редакторов не обезличиваются автоматически.

### TEST 12. Находки колоноскопии Compact

`core/colon_findings.py` задаёт формы ободочной (`stomach`) и прямой (`esophagus`) кишки. При загрузке `load_forms` дополняет профиль колоноскопии в памяти. Авторские формы и одноимённые модули имеют приоритет в пределах отдела без учёта регистра. Проверка размера и обработка уточнения применяются только к штатным формам.

При сохранении форм колоноскопии в `finding_forms.json` записывается дополнительный флаг `colon_defaults_v1` со значением `true`. После этого загрузчик использует сохранённый набор, чтобы удалённые или переименованные формы не вернулись при запуске. Версия формата остаётся прежней.

### TEST 11. Действия из текста Compact

В Compact выделите текст в одном отделе без заголовка и откройте меню правой кнопкой мыши. Пять действий — находка, переключатель, вариант замены, изменяемое число и шаблон. Диалоги в `ui/inline_dialog.py`, формы в `core/inline_forms.py`, меню в `ui/compact_workspace.py`.
Замена и изменяемое число требуют уникальности выделения в основном тексте отдела. Текущий протокол не меняется автоматически. Данные хранятся в форматах TEST 10 без миграции, флажок и шаблон сохраняются с действием `append`.
В формах находок и параметров доступны быстрые значения размера в сантиметрах.
Двойной щелчок открывает активную редактируемую находку без ручной правки отдела, включая нужную запись. При неоднозначности сохраняется обычное выделение слова. Используйте обезличенные шаблоны.

### Конструктор находок, параметров и классификаций

`ui/finding_builder.py` редактирует копию определений. В `core/finding_builder_rules.py` вынесены подбор ключа, разбор строки вариантов и пример заполнения без Tk. Предпросмотр использует `render_row` для находок и `render_parameter` для параметров и классификаций. Перед сохранением конструктор проверяет формы через `validate_form` или `validate_parameter`. Для сравнения с активной формой важны и отсутствующие необязательные ключи, поэтому при просмотре пустые шаблоны в словарь не добавляются.

### TEST 10. Параметры исследования

В Compact классические варианты по-прежнему читаются из текстов профиля. `ui/exam_controls.py` управляет прежними переменными выбора. Для доступа «Через ТСТ» при загрузке исправляется только точное совпадение со старой штатной трансназальной формулировкой. При открытии профиля файлы вариантов не переписываются.

Конструктор сохраняет определения отдельно в `exam_parameters.json` в папке текстов. Формат версии 1 содержит `profiles → профиль → отдел → имя`. К полям формы находки добавляется `action` со значением `append`, `paragraph`, `phrase` или `conclusion`. Для `phrase` поле `target` должно встретиться ровно один раз. До записи проверяются определения и изменения активных параметров.

Значения хранятся в `module_params[отдел]["__exam__"]` как JSON-строки по именам параметров. Для неполного осмотра используется ключ `__incomplete__` с полями `level` и `reason`. В этом режиме выбор обычного варианта исключается из автозаключения. Допускается отсутствие нового файла в профиле TEST 9. Перенос в более старую сборку новых параметров не предусмотрен.

### TEST 8. Поиск шаблонов

`AppStateStoragePathsMixin._load_profile_settings` передаёт загруженные настройки в `core/services/doc_templates.py`. Функция `resolve_doc_templates` возвращает копию с путями к шаблонам протокола и согласия. Каталог для поиска определяет `get_app_dir()`. В сборке это каталог EXE, при запуске исходников — корень проекта. Поиск ограничен первым уровнем `doc` и включёнными форматами. Файлы блокировки Word пропускаются. Чтение настроек не записывает их на диск. Шаблоны остаются вне дельта-пакета.

### TEST 7. Локальная публикация на VPS

В режиме `--local` скрипт `scripts/compact_mirror.py` формирует тот же индекс Compact из каталога патчей администратора. Клиенты начиная с TEST 5 используют существующий протокол. Загрузка из GitHub и таймер отключены. ZIP сверяется с манифестом и хешами файлов до публикации. Один и тот же переход нельзя заменить другим архивом. Индекс заменяется атомарно последним. Файл привязки к VPS распространяется отдельно и не входит в базовые файлы локального патча. Подробности в [инструкции для VPS](scripts/COMPACT_VPS.md).

Для прямого обновления `scripts/package_compact.py` принимает дополнительные пары `--also-from VERSION ZIP` в режиме отдельной привязки к VPS (`-`). Каждая дельта рассчитывается между своей базой и целевой сборкой. Сборщик применяет её к временной копии и сверяет итоговый список файлов и хеши с целевой сборкой. Выдача архивов начинается после проверки всех переходов. Клиент выбирает самый новый выпуск с патчем для точной установленной версии. Если прямой патч пропущен при публикации, клиент может предложить промежуточный выпуск.

### TEST 5. Канал Compact

Для версий вида `2.1.6-compact-test5` обработчик `ui/online_updates.py` использует `core/services/compact_update.py`. В дистрибутив входит `compact-server.json` с адресом IPv4 в поле host и публичным PEM сертификатом в поле certificate. Клиент проверяет адрес и сертификат локально для этого соединения с TLS 1.2 или выше. Порт 8443, путь `/endohelper/test/index.json`, канал `endohelper-compact-v1`. Произвольные URL и перенаправления из ответа не используются. Обе ветки используют общую проверку размера, SHA-256, типа пакета и базовых файлов.

Установка зеркала на Ubuntu с Docker выполняется командой `sudo bash scripts/install_compact_mirror.sh АДРЕС_IPv4`. Сервис systemd от пользователя ehmirror каждые 10 минут сверяет до 50 выпусков из Talery/EndoHelper-releases. Публикуются только индекс и проверенные патчи предварительных выпусков Compact. Индекс заменяется после полной синхронизации. При ошибке сохраняется прежняя копия. Контейнер endohelper-compact выдаёт файлы в режиме чтения. Административных маршрутов нет. Проверка вручную выполняется командой `sudo systemctl start endohelper-mirror.service`. Журнал доступен через `journalctl -u endohelper-mirror.service`.

Сертификат создаётся на 5 лет. Перед его истечением необходимо выпустить обновлённый комплект доверия и проверить переход клиентов. В дистрибутив переносится только публичная часть /opt/endohelper-compact/tls.pem. Закрытый ключ tls.key остаётся на VPS.

### TEST 4

`ui/protocol_review.py` вызывает правила `core/smart_protocol.py` при ручной проверке, перед одиночной печатью протокола и формированием файла. Согласия, пакетные действия и предпросмотр обходят окно замечаний. Правила используют локальное сравнение фраз и настроенных заключений. Они не оценивают диагноз. В `ui/finding_form.py` расширенная форма применяется при совпадении раздела, имени, операции, поля и значения штатной правки эрозий. Для прочих форм остаётся подстановка параметров шаблона.

В изолированной копии Windows CI сценарий `python -m scripts.check_compact` проверяет окно при клиентской области 1000 × 660 и переключает все профили на тестовых данных. Реальные Word и принтер проверяются отдельно.

В TEST 3 окна используют `ui/compact_dialogs.py` и `ui/editors/compact_tabs.py` при активном компактном режиме. Профильные данные, файловые форматы и обработчики импорта остаются общими. Форма настроек проверяет только изменённый путь. Полная проверка выполняется при открытии, применении и по запросу. Сценарий Windows CI открывает вкладки обычного и операционного профилей, проверяет размеры полей, поиск настроек и чтение после записи во временную копию.

## 1. Назначение
`EndoHelper` — Windows-first приложение на `Python + Tkinter` для генерации протоколов:
- источник данных: таблица пациентов (`xlsx/xlsm/ods`);
- результат: заполненный шаблон (`doc/docx/docm/dotx/dotm/odt`).

Основной пользовательский поток:
1. Выбор профиля (гастро/колоно/бронхо/операция).
2. Выбор таблицы и шаблона.
3. Ввод `№ исследования`.
4. Формирование, предпросмотр или печать.

## 2. Актуальная архитектура
Текущая модель — композиция контроллеров вокруг `EndoHelperApp`:
- UI: `endohelper/ui/app_ui*.py`, `protocol_*`, `windows_*`
- контроллеры: `actions_controller.py`, `menu_controller.py`, `state_manager.py`
- сервисы: `endohelper/core/services/*`
- движки: `endohelper/engines/*`
- оркестрация старта/остановки: `endohelper/ui/app_lifecycle.py`

Пакет `endohelper/core/services` теперь совмещает два режима:
- direct submodule imports — предпочтительный путь для нового кода;
- lazy compatibility facade в `endohelper/core/services/__init__.py` — для legacy import-путей и patch-точек без eager loading всех сервисных модулей.

Главное окно:
- класс `EndoHelperApp` в `endohelper/ui/app.py`;
- делегирует публичные действия в controllers (`actions/menu/state`);
- runtime-сервисы в `endohelper/ui/app_services.py`.
- delegate bridge-слой `actions/menu/state` вынесен в `app_actions_bridge.py`, `app_menu_bridge.py` и `app_state_bridge.py`, а `EndoHelperApp` оставлен composition-root + lifecycle-фасадом.
- UI-лог строится через `UILoggerMixin` + `AppLogService`; `EndoHelperApp` не дублирует log-методы поверх service-слоя.
- operation-specific слой панели управления разложен на `endohelper/ui/app_ui_operation_controls.py` (facade), `app_ui_operation_controls_visibility.py` и `app_ui_operation_controls_base.py`.
- `endohelper/ui/app_ui_controls.py` оставлен совместимым фасадом, а логика run-panel/header вынесена в `app_ui_controls_run_panel.py` и `app_ui_controls_header.py`.
- `endohelper/ui/app_ui_protocol_panel.py` оставлен compatibility facade protocol-panel слоя, а helper/runtime и UI-builder логика вынесены в `app_ui_protocol_panel_base.py` и `app_ui_protocol_panel_view.py`.
- `endohelper/ui/windows_settings_hub_view.py` оставлен shell-фасадом окна настроек, а tab-builder логика вынесена в `endohelper/ui/windows_settings_hub_view_tabs.py`.
- `endohelper/ui/windows_settings_hub_state.py` оставлен compatibility facade state-слоя окна настроек, а form-state/apply и operation-source helper-логика вынесены в `windows_settings_hub_state_values.py` и `windows_settings_hub_state_operation.py`.
- `endohelper/ui/windows_settings_hub_state_operation.py` дополнительно сокращен до compatibility facade, а list/select и edit/default/column-mapping helper-логика разложена по `windows_settings_hub_state_operation_list.py` и `windows_settings_hub_state_operation_edit.py`.

## 3. Ключевые подсистемы

### 3.1 Генерация
- `endohelper/core/services/generation_service.py` — валидация и подготовка.
- `endohelper/core/services/generation_service_runtime.py` — compatibility helper-логика `generation_service` с сохранением patchable alias-точек в фасаде.
- `endohelper/core/generator.py` — совместимый фасад подготовки полей документа и lookup study row.
- `endohelper/core/generator_runtime.py` — совместимый helper-facade `generator`.
- `endohelper/core/generator_runtime_cells.py` — column/cell parsing, header helpers и column validation.
- `endohelper/core/journal_columns.py` сопоставляет полные заголовки первой строки по словарю синонимов. Учитывает ручные стартовые ячейки и точные нестандартные названия из профиля. Одинаковые заголовки проверяются до преобразования строки в словарь. Поиск и подготовка полей используют общий путь `lookup_study_row`. При неоднозначности возникает `StudySelectionError`, при включённом `ignore_empty` допустимо отсутствие номера аппарата и отделения.
- `endohelper/core/generator_runtime_rows.py` — row lookup/normalization/replacements и `StudyRow` building.
- `endohelper/core/generator_runtime_prepare.py` — template/output/input-validation и final word fields helper-логика.
- `endohelper/ui/app_actions_generation.py` — compatibility facade generation-слоя для `AppActionsMixin`.
- public orchestration `generate/generate_batch` и `preview/print_last` вынесена в `app_actions_generation_generate.py` и `app_actions_generation_preview.py`.
- `endohelper/ui/app_actions_generation_internal.py` — compatibility facade generation-helper слоя.
- `endohelper/ui/app_actions_generation_sync.py` — sync helper-слой generate/preview/print/fill.
- `endohelper/ui/app_actions_generation_prepare.py` — request/payload/replacements helper-слой генерации.
- `endohelper/ui/app_actions_generation_mode.py` — mode/filename/operation-fields helper-слой генерации.
- `endohelper/core/services/document_service.py` — fill/preview/print.
- `endohelper/core/services/operation_service.py` — валидация и сбор полей для режима `operation`.
- `endohelper/core/services/operation_service_runtime.py` — compatibility helper-логика `operation_service` для operation bases/time/field-building.

### 3.2 Протокол и модули
- `endohelper/core/services/protocol_service.py` — совместимый фасад сервиса протокола: публичные wrappers, patchable entrypoints и orchestration.
- `endohelper/core/services/protocol_service_runtime.py` — совместимый helper-facade для `protocol_service`.
- `endohelper/core/services/protocol_service_runtime_common.py` — defaults/variants/assets helper-логика `protocol_service`.
- `endohelper/core/services/protocol_service_runtime_modules.py` — cache/module rows/section text helper-логика `protocol_service`.
- `endohelper/core/services/protocol_service_runtime_conclusion.py` — conclusion alias/priority helper-логика `protocol_service`.
- `endohelper/core/protocol_modules.py` — загрузка/применение модулей.
- `endohelper/ui/protocol_modules_editor.py` — рендер `Доп. находок` и insert-модулей.
- `endohelper/ui/protocol_runtime.py` — compatibility facade `ProtocolRuntimeMixin` и patchable entrypoint `build_protocol_conclusion_text`.
- `endohelper/ui/protocol_runtime_conclusion.py` — conclusion/module-selection/runtime helper-логика `ProtocolRuntimeMixin`.
- `endohelper/ui/protocol_runtime_manual.py` — manual-override/auto-findings state helper-логика `ProtocolRuntimeMixin`.
- `endohelper/ui/protocol_controller.py` — orchestration-слой действий протокола и публичная точка входа для `ProtocolRuntimeMixin` / UI.
- `endohelper/ui/protocol_controller_findings.py` — bridge-mixin ручной синхронизации секций/заключения с `_app`.
- `endohelper/ui/protocol_controller_findings_chunks.py` — compatibility facade chunk helper-слоя findings.
- `endohelper/ui/protocol_controller_findings_chunks_base.py` — base chunk split/merge/remove helper-логика findings-слоя.
- `endohelper/ui/protocol_controller_findings_chunks_markers.py` — compatibility facade marker helper-слоя findings.
- `endohelper/ui/protocol_controller_findings_chunks_markers_codec.py` — marker encode/decode и low-level chunk matching helper-логика findings-слоя.
- `endohelper/ui/protocol_controller_findings_chunks_markers_runtime.py` — insert/remove/apply/revert marker helper-логика findings-слоя.
- `endohelper/ui/protocol_controller_findings_replacements.py` — compatibility facade replacement/diff helper-слоя.
- diff/pair и apply/anchor replacement helper-логика вынесена в `protocol_controller_findings_replacements_diff.py` и `protocol_controller_findings_replacements_apply.py`.
- `endohelper/ui/editors/tab_common.py` — общий pure-helper слой для editor tabs: file options, selected option/section, legacy fallback path, listbox selection/sync.
- `endohelper/ui/editors/templates_tab.py` — thin shell `TemplatesTab` с UI wiring и совместимыми wrapper-методами.
- `endohelper/ui/editors/templates_tab_runtime.py` — owner/path/file-default helper-логика `TemplatesTab`.
- `endohelper/ui/editors/templates_tab_state.py` — консолидированный state/action слой `TemplatesTab` (drafts, select, save, add/delete variant).
- `endohelper/ui/editors/modules_tab_state.py` — compatibility facade для state/action слоя `ModulesTab`.
- `endohelper/ui/editors/modules_tab_state_patches.py` — patch form/list helper-логика `ModulesTab`.
- `endohelper/ui/editors/modules_tab_state_modules.py` — draft/select/save/order helper-логика `ModulesTab`.
- legacy `modules_tab_current.py`, `modules_tab_drafts.py`, `modules_tab_list.py`, `modules_tab_modules.py`, `modules_tab_patches.py`, `modules_tab_vars.py` удалены после вывода из активного import graph.
- `endohelper/ui/editors/operation_bases_tab_state.py` — list/detail state/action слой `OperationBasesTab` с сохранением прежнего публичного API tab-класса через thin wrappers.
- `endohelper/ui/app_state_init.py` — compatibility facade init-слоя состояния приложения.
- `endohelper/ui/app_state_init_vars.py` — инициализация path/flags/sheet vars для состояния приложения.
- `endohelper/ui/app_state_init_runtime.py` — orchestration `init_state` и runtime/container defaults.
- `endohelper/ui/app_state_profile_meta.py` — compatibility facade profile/meta-слоя состояния приложения.
- `endohelper/ui/app_state_profile_meta_geometry.py` — geometry helper-логика и нормализация window geometry.
- `endohelper/ui/app_state_profile_meta_sections.py` — profile/sections/title/placeholders helper-логика.
- `endohelper/ui/app_state_storage.py` — compatibility facade storage-слоя состояния приложения.
- `endohelper/ui/app_state_storage_migrate.py` — helper-логика миграции legacy template/module файлов профиля.
- `endohelper/ui/app_state_storage_paths.py` — profile paths/texts-dir/settings helper-логика.
- `endohelper/ui/protocol_editor_profile.py` — compatibility facade profile-слоя окна редактора протоколов.
- `endohelper/ui/protocol_editor_profile_resolve.py` — resolve helper-логика профиля/section maps/editor texts dir.
- `endohelper/ui/protocol_editor_profile_switch.py` — orchestration логика profile switch из редактора.
- `endohelper/ui/protocol_editor_preview.py` — compatibility facade preview-слоя редактора протоколов.
- `endohelper/ui/protocol_editor_preview_sources.py` — source collection helper-логика live preview.
- `endohelper/ui/protocol_editor_preview_render.py` — render/refresh helper-логика live preview.
- `endohelper/ui/app_state_runtime.py` — compatibility facade runtime-слоя состояния приложения.
- `endohelper/ui/app_state_runtime_apply.py` — reset/apply helper-логика для profile switch и настроек runtime-состояния.
- `endohelper/ui/app_state_runtime_switch.py` — orchestration логика `switch_profile`.

### 3.3 Профили
- `endohelper/core/services/profile_service.py` — compatibility facade для профильного API и dataclass-типов.
- `endohelper/core/services/profile_service_specs.py` — реестр профилей, normalize/lookup логика и файлы секций.
- `endohelper/core/services/profile_service_paths.py` — path/migration/storage helper-логика профильных файлов.
- `profiles/<profile_id>/settings.json` и `replacements.json` — профильные настройки.

### 3.4 Импорт/экспорт бандлов
- `endohelper/core/services/bundle_export.py`
- `endohelper/core/services/bundle_import.py`
- `endohelper/core/services/bundle_diff.py`
- `endohelper/core/services/bundle_common.py` — compatibility facade и patchable hooks для bundle import/export preview.
- `endohelper/core/services/bundle_common_export_runtime.py` — runtime-логика сборки bundle-файлов и manifest.
- `endohelper/core/services/bundle_common_preview_runtime.py` — runtime-логика preview/diff для import bundle.
- `endohelper/core/services/bundle_common_import_runtime.py` — runtime-логика import/rollback/apply bundle.
- `endohelper/core/services/bundle_common_support.py` — compatibility helper-facade bundle-подсистемы.
- `endohelper/core/services/bundle_common_support_core.py` — transaction/path/manifest helpers для bundle-подсистемы.
- `endohelper/core/services/bundle_common_support_diff.py` — diff/signature helpers для bundle preview.
- `endohelper/core/services/bundle_common_support_import.py` — JSON merge/import/text restore helpers для bundle import.
- legacy-facade: `profile_bundle_service.py`

### 3.5 Настройки и устойчивость записи
- `endohelper/config/atomic_io.py` — атомарная запись текста/JSON.
- `settings_store.py`, `replacements_store.py`, `profile_store.py` — persistence.

### 3.6 Локальное обновление сборки
- `endohelper/core/services/update_service.py` — публичный фасад подсистемы обновлений.
- `endohelper/core/services/update_service_runtime.py` — runtime-логика manifest/bundle validation, staging, backup, apply, rollback, autodetect install dir и embedded update source.
- `endohelper/updater_cli.py` — отдельный entrypoint updater-процесса без запуска основного Tkinter GUI; умеет работать как с embedded payload, так и с legacy zip-flow.
- `updater.py` — корневой launcher для сборки `EndoHelperUpdater.exe`.
- `build_update_bundle.py` — сборка `manifest.json` и zip-пакета обновления из `dist\EndoHelper`.
- Startup preflight встроен в `endohelper/app.py`: сначала он ищет update bundle в корне установленной папки приложения (`EndoHelper-*-update.zip`), затем fallback-ом проверяет `%LOCALAPPDATA%\EndoHelper\updates\pending`. Если пакет найден, основной GUI-процесс делегирует обновление внешнему updater-у и не пытается обновлять себя сам.
- `manifest.json` пакета теперь хранит `changelog`; updater перед apply показывает подтверждающее окно с версиями `current -> target` и текстом изменений.
- `build_win7_onedir.bat` теперь спрашивает версию релиза и записывает её в `endohelper/__init__.py` перед сборкой `PyInstaller`, канонического update bundle и standalone updater exe.
- Релизный batch-поток требует `update_changelog.txt` в корне репозитория и передаёт его в `scripts\build_update_bundle.py` через `--changelog-file`.
- `scripts\build_update_bundle.py` поддерживает `--changelog-file`, `--changelog-text` и fallback на `update_changelog.txt` в корне репозитория для ручных/нестандартных вызовов.
- Standalone релизный артефакт `dist\updates\EndoHelperUpdater-<version>.exe` содержит внутри канонический update zip (`EndoHelper-embedded-update.zip`) и может запускаться из произвольной папки.
- При ручном запуске standalone updater открывает отдельное окно с двумя полями: папка установленного `EndoHelper` и zip-пакет обновления. Оба поля по возможности предзаполняются из уже существующей логики autodetect (`--app-dir`, директория процесса, текущая рабочая директория, bundle рядом с приложением, pending bundle, embedded payload).
- Для Win7 SP1 auto-update разрешён только из user-writable install location; protected paths вроде `Program Files` блокируются заранее и не ведут к UAC prompt.
- Канонический update bundle по-прежнему намеренно исключает `EndoHelperUpdater.exe`, чтобы не делать self-replace running updater-процесса; embedded standalone exe использует этот же bundle как payload, а не отдельный формат.
- Текущая итерация не обновляет сам bootstrap-updater; изменение updater-логики требует перевыпуска standalone `EndoHelperUpdater-<version>.exe` или нового базового дистрибутива.

## 4. Поддерживаемые профили и секции
- `gastroscopy`: пищевод/желудок/ДПК.
- `colonoscopy`: прямая кишка/ободочная/терминальный отдел.
- `bronchoscopy`: трахея/главные и сегментарные бронхи (2 секции).
- `operation`: отдельная форма операционного протокола (эндоскопические секции скрыты в UI).

## 5. Текущее UI-поведение
- Индикатор занятости: крутящийся кружок в блоке `Режим` (справа).
- Кнопка `...` рядом с `№ исследования` открывает текущую таблицу.
- В режиме `Операция` доступны поля:
  - `№ протокола операции` (вручную),
  - `База`,
  - `Время начала (HH:MM)`,
  - `Время окончания (HH:MM)`,
  - `Врач-анестезиолог` (обязателен).
- В режиме `Операция` блок `Текст эндоскопического протокола` и рабочая область секций скрываются.
- Выпадающий список в `№ исследования` отключён (обычное поле ввода).
- Сохранённая геометрия окна нормализуется: окно не должно открываться вне экрана.
- В `Доп. находках`:
  - 5 пунктов на колонку;
  - порядок модулей задаётся в редакторе протоколов (`↑/↓`) и сохраняется;
  - ручной текст секции и ручное заключение не перезаписываются автопересборкой при смене модулей;
  - при нуле модулей блок `Доп. находки` скрывается только для соответствующего раздела;
  - `База` управляется отдельно чекбоксами настроек и рендерится выше поля текста.
- В редакторе шаблонов поддержан выбор `База по умолчанию` по разделам (`defaults.json::__base_default__`).
- В UI удалена очистка лога (кнопка и контекстное действие).
- В редакторе протоколов Live Preview временно отключён (hotfix).

## 6. Форматы и движки

### 6.1 Таблицы
- `.xlsx/.xlsm` — `sheet_xlsx_openpyxl.py`
- `.ods` — `sheet_ods.py`
  - stdlib fallback parser/helper-слой: `sheet_ods_stdlib.py`

### 6.2 Шаблоны
- Word COM (`.doc/.docx/.docm/.dotx/.dotm`) — `template_word_com_placeholders.py`
  - внутренний модуль замены плейсхолдеров/обхода range: `word_com_replace_helpers.py`
  - внутренний модуль UI/print helper-логики: `word_com_ui_print_helpers.py`
    - COM-safe property access вынесен в `_safe_word_get/_safe_word_set`;
    - snapshot/restore UI state опирается на typed dataclass `_WordUiState`, а старые helper-имена оставлены совместимыми.
  - внутренний модуль runtime/cache helper-логики: `word_com_runtime_helpers.py`
  - внутренний модуль path/format/save helper-логики: `word_com_path_helpers.py`
  - внутренний модуль preview-temp helper-логики: `word_com_preview_helpers.py`
  - внутренний модуль типизированных COM-исключений: `word_com_error_types.py`
- ODT (`.odt`) — `template_odt_placeholders.py`
- `template_word_com_placeholders.py` теперь служит compatibility facade Word COM engine; runtime-методы `WordComPlaceholderEngine` вынесены в `template_word_com_engine_runtime.py`.

Реестр: `endohelper/engines/registry.py`.

#### Пробный режим предпросмотра Word

Флаг `word_preview_process` по умолчанию выключен. При его включении фоновый предпросмотр Word использует `engines/word_preview_process.py`. Вызов из рабочего потока запускает дочерний процесс Python при первом запросе. Процесс повторно используется, чтобы сохранить интерактивный сеанс Word. Путь и поля передаются через канал в памяти. Ответ проверяется по идентификатору запроса.

Таймаут относится к предпросмотру после подготовки полей. При потере ответа результат неизвестен. Приложение сбрасывает канал, останавливает свой дочерний процесс Python и возвращает управление через обычный обработчик ошибки. Следующий ручной запрос создаёт новый процесс. При штатном закрытии сеанс Word очищается в процессе, который им владеет. После принудительной остановки могут остаться сеанс Word и копия исходного шаблона. Для старых копий действует существующая очистка при запуске.

### 6.3 Плейсхолдеры режима operation
Для шаблонов режима `operation` поддерживаются:
- `OperationProtocolNum`
- `StudyNum`
- `OperationStartDateTime`
- `OperationEndDateTime`
- `OperationDuration`
- `OperationCode`
- `OperationName`
- `OperationMainDisease`
- `OperationDescription`
- `OperationMedicalDevices`
- `AnesthesiologistName`

Совместимые общие поля:
- `PatientName`
- `BirthDate`
- `Date`
- `DoctorName`
- `NurseName`
- `ProtocolNum`

## 7. Тестирование
Базовая команда:
`python -m unittest discover -s tests`

Текущий baseline (локально, 12 марта 2026):
- `Ran 512 tests`
- `OK`

## 8. Сборка под Win7

Разрядность сборки задаёт интерпретатор Python 3.8.10. Для x86 используется `venv38_x86`, выходной каталог `dist\x86\EndoHelper`. Для x64 сохранены `venv38` и `dist\EndoHelper`. Модуль `scripts/win7_spec_support.py` выбирает UCRT из Windows SDK той же разрядности, проверяет поле Machine в PE-заголовках EXE, DLL и PYD и сверяет файлы UCRT с SDK. В CI проверяются оба варианта, выпуск обновлений остаётся на x64.

В пробной сборке x86 отключены обработка отложенных пакетов, проверка обновлений из меню и ручная установка патчей. При переходе на новую версию нужна отдельная папка с полной сборкой. Описание обновлений в разделе 3.6 относится к x64.

- зависимости: `requirements-win7.txt`
- сборка: `build_win7_onedir.bat`
- конфигурация сборки: `EndoHelper.spec`
- updater-сборка: `EndoHelperUpdater.spec`
- пакет обновления: `scripts/build_update_bundle.py` -> `dist\updates\*.zip`

## 9. Структура документации
- `README.md` — пользовательские и эксплуатационные инструкции (source of truth по запуску и UI-потоку).
- `manual_smoke_phase4.md` — проверочный smoke-чеклист (source of truth для ручной регрессии).
- `release_checklist.md` — source of truth по релизному процессу one-dir сборки и локального update bundle.
- `release_template.md` — шаблон release notes и содержимого `update_changelog.txt` для очередного выпуска.
- `release_notes_1.0.0.md` — зафиксированное описание выпуска `1.0.0` с артефактами, ограничениями и changelog.
- `DOCUMENTATION.md` (этот файл) — архитектура, подсистемы, форматы и технические зависимости.
- `reforming.md` — статус реформинга, backlog и ближайшие этапы.
- `refactoring.md` — архивный маркер старого плана, без активных требований.
