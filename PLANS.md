# PLANS.md

Обновлено 24 декабря 2026
Ветка `agent/feat-compact-win7-x86`

## Оптимизация EndoHelper Compact

- Этап 4. Закрепить тестами цикл редактирования и сохранения в Tk. Проверить, что правка подписи не меняет варианты выбора, а просмотр активной формы не дописывает необязательные тексты. Сохранить настройки автоматической нормы.
- Вынести из `ui/finding_builder.py` подбор ключа, разбор вариантов и подготовку примера. Проверить их без Tk, использовать существующие валидаторы и рендереры. Запустить тесты этапа 4 из reforming.md, новые тесты конструктора и пробные проверки Ruff и mypy для Python 3.8 без изменения зависимостей проекта.

- Этап 2. Устранить цикл при первом импорте сервиса профилей, проверить границы ядра и измерить загрузку библиотек до ввода номера. Сравнить запуск и первый поиск по одному учебному XLSX, сохранить индекс и выбор строки. Проверить отдельно `python -m unittest tests.test_services_package`, затем тесты этапа 2 из reforming.md.
- [Порядок работ, критерии готовности и проверки](reforming.md#оптимизация-compact). Сохраняем Python 3.8 и поддержку Windows 7 SP1 x86/x64.
- Первые замеры и тест зависания показали, что предпросмотр блокирует следующие офисные задачи. По плану переходим к этапу 3.
- Испытать отдельный процесс только для предпросмотра Word под выключенным по умолчанию флагом `word_preview_process`. При таймауте сохранить ввод, отбросить поздний ответ и разрешить следующую команду. Не повторять запрос автоматически и не завершать пользовательские сеансы Word.
- Проверить через `python -m unittest tests.test_word_preview_process tests.test_word_preview_pilot tests.test_office_stall tests.test_app_lifecycle`. До включения по умолчанию проверить обе сборки Windows, открытые документы с правками и очистку временных копий.

## Профиль гастроскопии «Дефолт» для Compact TEST 17

- Проверить порядок описаний, неизменённые отделы, сочетания находок и возврат нормы. Оставить желчь обычным переключателем содержимого желудка.
- Обновить состав и тексты форм, рассчитывать тип атрофии по распространению и заключение при эрозиях по дну. Сохранить чтение прежних форм.
- Запустить `python3 -m unittest tests.test_gastro_profile tests.test_finding_forms tests.test_finding_hit tests.test_finding_windows tests.test_profile_bundle_service`. Проверить импорт и работу в Tk.
- Собрать совместимую версию через Win7 CI Build. В закрытом разделе EndoCore разместить профиль и сборку отдельно от прежних архивов. Проверить доступ и контрольные суммы.

## Формы пищевода в Compact TEST 16

- Оставить в пищеводе четыре формы. Не менять состав желудка и ДПК.
- Для неэрозивного эзофагита оставить выбор локализации и состояния слизистой, выводить одно фиксированное заключение. Для эрозивного описать слизистую, количество, длину и распространение дефектов с сохранением LA. Вставлять описание на место нормы слизистой, сохранять ручные дополнения и редактирование каждой записи.
- Для ВРВП начать описание с локализации, принимать диаметр в см и проверить расчёт степени в старых формах с мм.
- В ГПОД использовать одно расстояние от диафрагмального сужения и два варианта смыкания кардии.
- В конструкторе находок скрыть дополнительные настройки до запроса. Проверить ввод, сохранение, правку и удаление через `python3 -m unittest tests.test_gastro_profile tests.test_finding_hit tests.test_finding_windows`.

## Автоматическая норма в профиле гастроскопии

- Убрать выбор «С находками». Из описания нормы исключать только затронутые фразы, возвращать их при снятии последней соответствующей находки. Сохранить вариант оперированного желудка и редактирование в конструкторе.
- Вычислять LA по длине и распространению дефекта, степень ВРВП по диаметру. Оставить в описании признаки, в заключении степень. Упростить выбор атрофии, разделить гастрит и пангастрит.
- Проверить граничные значения и импорт через `python3 -m unittest tests.test_gastro_profile tests.test_finding_forms tests.test_finding_hit tests.test_profile_bundle_service`. В Tk проверить добавление, правку, сочетания и удаление находок. Сравнить замены после экспорта и отделить новый комплект от TEST 15.

## Журнал в режиме «Операция»

- Воспроизвести расхождение между кнопкой «…», поиском и формированием. Использовать привязку базы, а для баз без привязки — таблицу по умолчанию. При отсутствующей привязке к конкретному файлу исключить подстановку другого журнала.
- Показать путь в подсказке, сохранить привязки при редактировании настроек и проверить сброс. Сохранить чтение старых профилей с одной таблицей без изменения формата настроек.
- Проверить через `python3 -m unittest tests.test_ui_actions_service tests.test_ui_phase1_regressions tests.test_windows_settings_hub_state tests.test_ui_state_profile tests.test_patient_session` и в Tk с разными учебными журналами.

## Пробная portable-сборка Compact TEST 15 для Windows 7 SP1 x86

- Из одного исходного кода получить отдельные папки x86 и x64 с обоими EXE. Выбирать UCRT по разрядности Python 3.8.10, проверять архитектуру EXE, DLL и PYD и совпадение UCRT с SDK. Не менять версии библиотек.
- На x86 до испытания на рабочем ПК отключить поиск, запуск и применение патчей, включая ручной установщик. Сохранить каналы Compact и стабильных выпусков x64, исключить x86 из публикации патчей.
- Проверить `python3 -m unittest tests.test_win7_runtime tests.test_update_service tests.test_updater_cli` и тесты онлайн-обновлений. В Windows CI проверить сборку, запуск приложения и `EndoHelperUpdater.exe --help` для обеих архитектур.
- На Windows 7 SP1 x86 проверить запуск из новой папки, поиск по обезличенной таблице, Word, согласие, предпросмотр и печать. После этого отдельно согласовать выпуск раздельных патчей.

## Рабочий профиль гастроскопии для Compact TEST 15

- Подготовить отдельный набор текстов для импорта в существующую установку. Сохранить настройки, словари замен, остальные профили и формат пакета. Персональные данные в Git не добавлять.
- Перевести старые кнопки в редактируемые формы пищевода, желудка и ДПК. Исключить дубли и противоречия с нормой. Связать класс LA с диапазоном размера и распространением дефектов в одном выборе.
- Проверить шаблоны, классы и повторный импорт через `python3 -m unittest tests.test_gastro_profile tests.test_finding_forms tests.test_profile_bundle_service`. В Compact проверить конструктор, несколько записей и правку после сохранения.
- Сравнить словари всех профилей после экспорта. Перед заменой закрытого пакета сохранить копию, проверить ZIP по HTTPS и отказ в доступе без авторизации.

## Выпуск Compact TEST 15

- Собрать версию с классификациями из TEST 14 и распознаванием семи полей журнала через Windows CI. Проверить `python3 -m unittest discover -s tests` и запуск EXE.
- Через `python3 -m scripts.package_compact` проверить прямой переход с каждой опубликованной версии TEST 5–13. Сохранить привязку к серверу и пользовательские данные. Опубликовать дельты по инструкции `scripts/COMPACT_VPS.md`, сверить индекс и скачанные пакеты по HTTPS.

## Распознавание столбцов журнала

- По заголовкам первой строки выбранного листа Excel или ODS определять дату и номер исследования, ФИО пациента, дату рождения, врача и медсестру. Сохранить приоритет ручных настроек и проверку обязательных полей при формировании.
- Использовать одни правила для поиска, подготовки документа и окна соответствия колонок. При нескольких кандидатах запросить уточнение, не подставлять данные наугад.
- Проверить перестановку столбцов, сокращения, повторяющиеся заголовки и ручной выбор через `python3 -m unittest tests.test_journal_columns tests.test_generator tests.test_generation_service tests.test_sheet_xlsx_engine tests.test_sheet_ods_engine tests.test_app_menu_pickers_selectors`.

## Популярные классификации

- В атласе показать до шести разделов с наибольшим числом открытий за 30 календарных дней по UTC. Сохранить поиск, фильтры, избранное и порядок полного каталога.
- Считать только открытия видимых страниц, ограничить повторы в одной вкладке. Хранить на сервере только дневные суммы по разделам. Сохранять работоспособность каталога при недоступности статистики.
- Проверить отсечение старых дат, повторные открытия, неверные ключи, порядок и пустой список через `python3 -m unittest tests.test_atlas_popular tests.test_endocore_site tests.test_atlas` и браузерные сценарии. Перед публикацией сохранить предыдущую конфигурацию и проверить главную, обновления, атлас и игру.

## Расширение атласа

- Добавить 19 классификаций и шкал для верхних отделов ЖКТ, кишечника, желчных путей и центральных дыхательных путей. У каждой страницы оставить критерии, наглядные примеры, ограничения и источники.
- Проверить происхождение и разметку снимков. Для остальных примеров показать подписанные условные схемы. Сохранить закладки, расширить фильтры и сборку без сети.
- Проверить `python3 -m unittest tests.test_endocore_site tests.test_atlas`, браузерную навигацию, формулы, все иллюстрации и автономную копию. При публикации сохранить резервную копию действующего атласа и проверить HTTPS.

## EndoCore Atlas

- Добавить к статическому сайту каталог классификаций по адресу `/atlas/`, поиск, фильтры, отдельные страницы и режим сравнения.
- Сверить критерии по профильным публикациям, указать на страницах источники и ограничения. Отделить учебные схемы от оригинальных эндоскопических снимков, указать авторство и лицензии. Не собирать сведения о пациентах.
- Проверить внутренние ссылки, доступность иллюстраций и фильтры. Прогнать `python3 -m unittest tests.test_endocore_site tests.test_atlas`, браузерные проверки на узких и широких экранах, повторно проверить сайт, скачивание и индекс после публикации.

## Сайт EndoCore

- Подготовить статические страницы обзора EndoHelper, загрузки, инструкции и истории Compact. Использовать локальные ресурсы и вымышленные примеры без форм сбора данных.
- Проверить навигацию и демонстрацию в браузере на узком и широком экране. Проверить целостность ZIP TEST 13 и совпадение SHA-256 после загрузки.
- Сохранить резервную копию заглушки, опубликовать через существующий HTTPS и повторно проверить сайт и индекс обновлений. Команды проверки описать рядом с исходниками сайта.

## Прямые обновления Compact

- Сохранить формат пакетов и клиент TEST 5+. За один запуск сборщика выпускать отдельную проверенную дельту для каждой указанной базовой версии. Не изменять уже опубликованные пары версий.
- Собрать переходы TEST 5–11 на TEST 13. Для TEST 7 учесть исходную сборку без ярлыка и сборку с привязкой к VPS. Сохранить серверную привязку, профили, документы и тексты. Оставить существующий переход TEST 12 без изменений.
- Проверить `python -m unittest tests.test_compact_update`, установку на чистых и настроенных копиях, выбор самого нового выпуска и совпадение контрольных сумм. Только после проверки публиковать индекс с прямыми переходами.

## TEST 13. Конфиденциальность пациентов

- Оставить сверку пациента в памяти, исключить запись и восстановление черновиков, последнего номера исследования и выгрузку текста журнала. Обработать данные прежних версий отдельно.
- Проверить настройки, экспорт профиля и документы. Сохранить формирование по явному запросу, исключить временные заполненные документы при просмотре и печати.
- Проверить синтетические данные через unit-тесты, Tk и повторный запуск. Перед выпуском проверить сборку и установку на копии TEST 12 без замены пользовательских файлов.

## TEST 12. Находки колоноскопии

- Добавить готовые формы дивертикулов, эрозий и язв ободочной кишки, эрозий и язв прямой кишки. Использовать конструктор, быстрые размеры, несколько записей и правку двойным щелчком.
- Приоритет у авторских форм и модулей TEST 11. Не изменять файлы при чтении, сохранять явное удаление форм при работе с конструктором. Не добавлять диагнозов и признаков, которые пользователь не выбрал.
- Проверить `python -m unittest discover -s tests`, сценарии Tk с черновиком, заключением и сменой профилей, сборку Windows и патч на копии TEST 11.

## TEST 11. Действия из текста Compact

- Из выделения в одном отделе создавать находку, флажок, вариант замены, изменяемое число и шаблон через короткий диалог. Не менять текущий протокол без явного действия. Использовать форматы TEST 10 и существующую проверку данных.
- Добавить быстрые значения в сантиметрах. Открывать активную находку двойным щелчком по соответствующему фрагменту с учётом номера записи. При неоднозначности сохранять обычное выделение слова.
- Проверить `python -m unittest discover -s tests`, сценарии Tk при 1024 × 768, старый профиль и черновик, сборку Windows и применение патча на копии TEST 10.

## TEST 10. Параметры исследования в Compact

- Заменить списки выбора вариантов быстрыми переключателями над находками, скрыть единственный вариант. Сохранить выбор, исходные тексты, значения по умолчанию, привязки заключения и пользовательские варианты TEST 9.
- Добавить неполный осмотр с уточнением уровня и причины. Исправить только известную ошибочную формулировку доступа через ТСТ. Проверить отмену, ручную правку, сброс, черновик и смену профиля.
- В редакторе оставить три основных раздела и дополнительные инструменты. Переиспользовать конструктор находок для собственных параметров, их действий и заключений. Новые определения хранить отдельно в exam_parameters.json без миграции старых данных. Режим операций и классический интерфейс сохранить.
- Проверить `python -m unittest discover -s tests`, интерфейс 1024 × 768, загрузку профиля TEST 9, сборку Windows и установку патча на копии с пользовательскими файлами.

## TEST 9. Конструктор находок Compact

- Хранить определения отдельно в finding_forms.json каталога текстов профиля. Проверять поля, условия и формы слов до сохранения. Сохранить совместимость с модулями TEST 8 и меню эрозий.
- Добавить в «Находки» конструктор с копированием, предпросмотром описания и заключения. Поддержать 1024 × 768 без новых зависимостей.
- Хранить экземпляры в параметрах модуля текущего черновика. Проверить независимое редактирование и удаление, отмену, сброс, смену пациента и сохранность ручного текста.
- Выполнить `python -m unittest discover -s tests`, проверить Tk, собрать Windows x64, применить патч на копии TEST 8 с пользовательскими данными.

## TEST 8. Поиск шаблонов в doc

- При загрузке профиля находить шаблоны рядом с EXE, сохраняя рабочие пути, выбранные вручную. Не менять таблицы и папку результатов.
- Открывать выбор шаблона в doc при отсутствии подходящего файла. Проверить перенос, выбор профиля и недоступный каталог.
- Выполнить `python -m unittest discover -s tests`, собрать Windows x64 и проверить переход с TEST 7 на копии с пользовательскими шаблонами.

## TEST 7. Обновления по IPv4

- Подготовить установку без домена, с локальным каталогом проверенных патчей и генерацией публичного compact-server.json на VPS. Сохранить режим зеркала GitHub.
- Проверить совместимость с уже собранным клиентом TEST 7, переход с предыдущих Compact, защиту локальной настройки и отказ при ошибке TLS.
- Выполнить `python -m unittest discover -s tests`, проверить скрипт установки и загрузку по HTTPS на локальном стенде.

## TEST 5. Обновления тестовой версии

- Добавить ручную проверку в компактные настройки и отдельную версию Compact. Сохранять подтверждение перед загрузкой и запуском установщика.
- На VPS зеркалировать только тестовые выпуски и проверенные патчи. Не отправлять на сервер данные исследований.
- Проверить фильтр версий, целостность ZIP, ошибку HTTPS, сохранность пользовательских данных, переход с TEST 4 и запуск сборки Windows.

## Тестовый интерфейс 1024 × 768

- TEST 4. Проверить на Windows контроль текста перед печатью, ввод параметров находок с предпросмотром и восстановление черновика только для найденной записи. Проверить возврат к первому пациенту в одном сеансе и отказ в доступе к хранилищу.
- TEST 3. Разместить настройки и редактор на 1024 × 768, сократить обращения к диску, проверить сохранение и повторное чтение тестовых данных.

- Перенести команды документа в строку номера исследования, закрепить автоматическое заключение, проверить размеры и видимость кнопок во всех профилях.
- Один редактор с границами разделов. Сохранить раздельные поля Word, настройки баз, находки и параметры, ручные правки и отдельную форму операции.
- Проверить размер рабочей области с учётом панели задач и меню. Отдельно проверить переключение профилей и действия с текстом.
- Проверки: `python -m unittest discover -s tests`, `python -m scripts.check_compact` на Windows и запуск обоих EXE. Только тестовая папка, без выпуска и патча.

## 2.1.6 · Печать при занятом шаблоне

- Изолировать открытие шаблона при печати и согласии. Проверить работу с заблокированным исходником и очистку копии после ошибки.
- Выполнить `python -m unittest discover -s tests`, собрать Windows x64 и проверить обновление 2.1.5 → 2.1.6.

## 2.1.5 · Предпросмотр Word на HDD

- Убрать SaveAs из предпросмотра, сохранить раздельные окна и защиту исходного шаблона. Генерация и печать работают по прежней схеме.
- Проверить `python -m unittest discover -s tests`, собрать Windows x64, сравнить время открытия и поведение после правок по разделу 4 ручной проверки на Windows 7 SP1.

## 2.1.4 · Повторная сборка Windows 7 SP1 x64

- Сохранить функции 2.1.3, проверить состав готового архива после упаковки и до публикации.
- Выполнить `python -m unittest discover -s tests`, собрать на Windows и проверить патч с 2.1.3 на копии установки.
- В полном ZIP оба EXE и библиотеки UCRT должны находиться в корне. Каждый файл UCRT должен совпадать с комплектом Windows SDK.

## 2.1.3 · Запуск Windows 7 SP1 x64 без системного UCRT

- Включить распространяемые библиотеки из Windows SDK в папку приложения и в отдельный установщик. Не брать системный UCRT машины сборки.
- Проверять архитектуру и состав до упаковки, сверять файлы сборки с SDK до запуска теста EXE.
- Запустить `python -m unittest discover -s tests`, собрать ZIP и проверить применение патча 2.1.2 → 2.1.3. Проверка на Windows 7 без KB2999226 выполняется отдельно.

## 2.1.2 · Исправления по результатам проверки 12 декабря 2026 года

- Исключить неоднозначный выбор пациента, зафиксировать данные операции до запуска задания, остановить вывод при сбое замены Word.
- Убрать временные копии обычной печати Word, ограничить журнал, сохранить открытые пользователем документы.
- Проверить таймеры, горячие клавиши, срок жизни результатов, кэш таблиц и отмену локального обновления.
- Проверка через `python -m unittest discover -s tests`, Windows CI и установку патча поверх публичной сборки 2.1.1. Целевая система — Windows 7 SP1 x64.

## Standalone updater exe (8 апреля 2026)
- [x] Добавлен standalone `EndoHelperUpdater-<version>.exe` с embedded canonical update zip.
- [x] Сохранён legacy flow через `dist\EndoHelper\EndoHelperUpdater.exe` и внешний `EndoHelper-<version>-<kind>-update.zip`.
- [x] Реализован autodetect папки установленного `EndoHelper` с fallback на ручной выбор каталога.
- [x] Обновлены release docs и smoke-checklist под новый поток сборки/обновления.
- [x] Прогнаны `python -m unittest discover -s tests`.

## Цель
- Выполнить первый безопасный шаг Фазы C.3: уменьшить связность `endohelper/ui/editors/modules_tab.py` за счет выноса чистой логики в helper-модуль.

## Ограничения
- Без изменения пользовательского поведения UI и публичных контрактов редактора.
- Минимальные правки только в релевантных файлах.
- Без новых зависимостей.

## Шаги
- [x] Зафиксировать рабочий план C.3 phase1.
- [x] Вынести чистую логику `ModulesTab` в `modules_tab_helpers.py`.
- [x] Переключить `modules_tab.py` на helper-функции без изменения поведения.
- [x] Добавить unit-тесты для helper-логики.
- [x] Выполнить полный прогон `python -m unittest discover -s tests`.

## Критерии готовности
- `modules_tab.py` стал меньше и проще за счет делегирования чистых вычислений.
- Все unit-тесты проходят без регрессий.
- Изменения атомарны и готовы к ревью/merge как отдельный этап C.3.

## Команда проверки
- `python -m unittest discover -s tests`

## C.3 Phase2 (templates_tab)
- [x] Вынести чистую логику `TemplatesTab` в `templates_tab_helpers.py`.
- [x] Переключить `templates_tab.py` на helper-функции без изменения поведения.
- [x] Добавить unit-тесты для helper-логики `TemplatesTab`.
- [x] Выполнить полный прогон `python -m unittest discover -s tests` (после phase2).

## C.3 Phase3 (app_menu sections)
- [x] Вынести чистые helper-функции секций меню в `app_menu_section_helpers.py`.
- [x] Переключить `AppMenuMixin` (`app_menu.py`) на helper-функции секционного меню.
- [x] Добавить unit-тесты для helper-логики секций меню.
- [x] Выполнить полный прогон `python -m unittest discover -s tests` (после phase3).

## C.3 Phase4 (text shortcuts split)
- [x] Вынести логику текстовых шорткатов из `app_utils.py` в `text_shortcuts.py`.
- [x] Сохранить обратную совместимость API через wrapper-функции в `app_utils.py`.
- [x] Добавить unit-тесты на новый модуль и wrapper-делегирование.
- [x] Выполнить полный прогон `python -m unittest discover -s tests` (после phase4).

## C.3 Phase5 (app_actions_generation split)
- [x] Вынести внутреннюю логику `AppActionsGenerationMixin` в `app_actions_generation_internal.py`.
- [x] Оставить `app_actions_generation.py` как публичный orchestration-слой без изменения поведения.
- [x] Проверить регрессионные сценарии генерации/предпросмотра/печати.
- [x] Выполнить полный прогон `python -m unittest discover -s tests` (после phase5).

## C.3 Phase6 (app_menu settings split)
- [x] Вынести блок сохранения/очереди настроек из `app_menu.py` в `app_menu_settings.py`.
- [x] Сохранить совместимость с существующими patch-точками (`endohelper.ui.app_menu.save_settings`).
- [x] Прогнать регрессионные тесты меню/настроек и полный `unittest`.

## C.3 Phase7 (app_menu settings hub split)
- [x] Вынести settings-hub логику из `app_menu.py` в `app_menu_settings_hub.py`.
- [x] Сохранить совместимость patch-точек (`endohelper.ui.app_menu.SettingsHubWindow`, `get_app_dir`, `open_folder`).
- [x] Прогнать регрессионные тесты меню/настроек и полный `unittest`.

## C.3 Phase8 (app_menu actions split)
- [x] Вынести menu-actions логику из `app_menu.py` в `app_menu_actions.py`.
- [x] Сохранить совместимость patch-точек в `endohelper.ui.app_menu` через lazy module lookup.
- [x] Прогнать регрессионные тесты меню/настроек и полный `unittest`.

## C.3 Phase9 (app_menu base sections split)
- [x] Вынести логику base-sections меню из `app_menu.py` в `app_menu_base_sections.py`.
- [x] Сохранить совместимость вызовов/patch-точек через lazy module lookup.
- [x] Прогнать регрессионные тесты секций меню и полный `unittest`.

## C.3 Phase10 (app_menu hotkeys split)
- [x] Вынести hotkeys-логику из `app_menu.py` в `app_menu_hotkeys.py`.
- [x] Сохранить совместимость вызовов/patch-точек через lazy module lookup.
- [x] Прогнать регрессионные тесты меню и полный `unittest`.

## C.3 Phase11 (app_menu compatibility wrappers split)
- [x] Вынести compatibility-wrapper логику из `app_menu.py` в `app_menu_compat.py`.
- [x] Сохранить совместимость patch-точек (`endohelper.ui.app_menu.*`) через lazy module lookup.
- [x] Прогнать регрессионные тесты меню и полный `unittest`.

## C.3 Phase12 (app_state profile/meta split)
- [x] Вынести profile/meta и window-geometry helper-логику из `app_state.py` в `app_state_profile_meta.py`.
- [x] Сохранить совместимость вызовов через lazy module lookup.
- [x] Прогнать `tests.test_ui_state_profile` и полный `unittest`.

## C.3 Phase13 (app_state storage split)
- [x] Вынести storage/migration helper-логику из `app_state.py` в `app_state_storage.py`.
- [x] Сохранить совместимость вызовов через lazy module lookup.
- [x] Прогнать `tests.test_ui_state_profile` и полный `unittest`.

## C.3 Phase14 (app_state runtime split)
- [x] Вынести runtime/profile-switch helper-логику из `app_state.py` в `app_state_runtime.py`.
- [x] Сохранить совместимость вызовов через lazy module lookup.
- [x] Прогнать `tests.test_ui_state_profile` и полный `unittest`.

## C.3 Phase15 (app_state init split)
- [x] Вынести `init_state` из `app_state.py` в `app_state_init.py`.
- [x] Сохранить совместимость вызовов через lazy module lookup.
- [x] Прогнать `tests.test_ui_state_profile` и полный `unittest`.

## C.3 Phase16 (app_menu_bundle split)
- [x] Вынести replacements-логику `app_menu_bundle.py` в `app_menu_bundle_replacements.py`.
- [x] Вынести import/export-логику `app_menu_bundle.py` в `app_menu_bundle_transfer.py`.
- [x] Сохранить публичный `AppMenuBundleMixin` и прогнать регрессионные тесты + полный `unittest`.

## C.3 Phase17 (app_menu_pickers split)
- [x] Вынести базовые pickers-методы `app_menu_pickers.py` в `app_menu_pickers_basic.py`.
- [x] Вынести sheet-selector/column-mapping логику в `app_menu_pickers_selectors.py`.
- [x] Сохранить публичный `AppMenuPickersMixin` и прогнать регрессионные тесты + полный `unittest`.

## C.3 Phase18 (protocol_editor profile split)
- [x] Вынести профильные резолверы и profile-switch логику `protocol_editor.py` в `protocol_editor_profile.py`.
- [x] Сохранить совместимость unit-тестов, вызывающих методы класса на `SimpleNamespace` (fallback module lookup).
- [x] Прогнать `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase19 (protocol_editor hotkeys split)
- [x] Вынести hotkeys helper-логику `protocol_editor.py` в `protocol_editor_hotkeys.py`.
- [x] Сохранить существующие горячие клавиши и toolbar hint-подпись без изменения поведения.
- [x] Прогнать `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase20 (protocol_editor hints split)
- [x] Вынести логику подсказок переменных `protocol_editor.py` в `protocol_editor_hints.py`.
- [x] Сохранить совместимость unit-тестов с вызовом методов на `SimpleNamespace` (fallback module lookup).
- [x] Прогнать `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase21 (protocol_editor preview split)
- [x] Вынести live-preview helper-логику `protocol_editor.py` в `protocol_editor_preview.py`.
- [x] Сохранить поведение live-preview без изменения пользовательского UX.
- [x] Прогнать `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase22 (app_utils display split)
- [x] Вынести display/FIO helper-логику `app_utils.py` в `app_utils_display.py`.
- [x] Оставить совместимый публичный API через wrapper-функции в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase23 (protocol_modules_editor helpers split)
- [x] Вынести helper-логику `protocol_modules_editor.py` в `protocol_modules_editor_helpers.py`.
- [x] Оставить `ProtocolModulesEditorMixin` как публичный facade-класс без изменения поведения рендера/inserts.
- [x] Прогнать `tests.test_protocol_modules_layout`, `tests.test_protocol_modules_visibility`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase24 (protocol_modules_editor insert split)
- [x] Вынести insert-логику `protocol_modules_editor.py` в `protocol_modules_editor_insert.py`.
- [x] Оставить `ProtocolModulesEditorMixin` как публичный facade-класс без изменения поведения вставки модулей.
- [x] Прогнать `tests.test_protocol_modules_layout`, `tests.test_protocol_modules_visibility`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase25 (app_utils tooltip split)
- [x] Вынести `ToolTip` из `app_utils.py` в `app_utils_tooltip.py`.
- [x] Сохранить совместимый публичный API через импорт `ToolTip` в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase26 (app_utils paths split)
- [x] Вынести path/open helper-логику `app_utils.py` в `app_utils_paths.py`.
- [x] Сохранить совместимый публичный API через wrapper-функции в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase27 (protocol_modules_editor render split)
- [x] Вынести render-логику `protocol_modules_editor.py` в `protocol_modules_editor_render.py`.
- [x] Свести `ProtocolModulesEditorMixin` к фасаду из трёх mixin-слоёв (`helpers`, `insert`, `render`) без изменения поведения.
- [x] Прогнать `tests.test_protocol_modules_layout`, `tests.test_protocol_modules_visibility`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase28 (app_utils protocol texts split)
- [x] Вынести `ensure_protocol_texts_near_exe` из `app_utils.py` в `app_utils_protocol_texts.py`.
- [x] Сохранить совместимый публичный API через wrapper-функцию в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase29 (app_utils logging split)
- [x] Вынести `setup_file_logger` из `app_utils.py` в `app_utils_logging.py`.
- [x] Сохранить совместимый публичный API через wrapper-функцию в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase30 (app_utils table headers split)
- [x] Вынести helper-логику получения заголовков таблицы из `app_utils.py` в `app_utils_headers.py`.
- [x] Сохранить совместимый публичный API и patch-точку `_table_headers_engine_for_ext` в `app_utils.py`.
- [x] Прогнать `tests.test_app_utils`, `tests.test_menu_service` и полный `unittest`.

## C.3 Phase31 (conclusion dragdrop math split)
- [x] Вынести чистые helper-вычисления (`drag_label`, index calculations) из `conclusion_dragdrop.py` в `conclusion_dragdrop_math.py`.
- [x] Сохранить совместимость API `ConclusionDragDropMixin` через wrapper-методы.
- [x] Добавить/прогнать `tests.test_conclusion_dragdrop_math` и полный `unittest`.

## C.3 Phase32 (conclusion dragdrop visuals split)
- [x] Вынести visual-helper методы `conclusion_dragdrop.py` в `conclusion_dragdrop_visual.py`.
- [x] Сохранить совместимость API `ConclusionDragDropMixin` через наследование от `ConclusionDragDropVisualMixin`.
- [x] Прогнать `tests.test_conclusion_dragdrop_math`, `tests.test_ui_protocol_mixin`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase33 (conclusion dragdrop events split)
- [x] Вынести event/offset helper-логику `conclusion_dragdrop.py` в `conclusion_dragdrop_events.py`.
- [x] Сохранить совместимость API `ConclusionDragDropMixin` через наследование (`events + visual` mixins).
- [x] Прогнать `tests.test_conclusion_dragdrop_math`, `tests.test_ui_protocol_mixin`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase34 (conclusion dragdrop offsets split)
- [x] Вынести offset/index/context helper-логику из `conclusion_dragdrop_events.py` в `conclusion_dragdrop_offsets.py`.
- [x] Сохранить совместимость API через наследование `ConclusionDragDropEventsMixin(ConclusionDragDropOffsetsMixin)`.
- [x] Прогнать `tests.test_conclusion_dragdrop_math`, `tests.test_ui_protocol_mixin`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase35 (text shortcuts bind split)
- [x] Вынести реализацию `_bind_text_widget_shortcuts` из `text_shortcuts.py` в `text_shortcuts_bind.py`.
- [x] Сохранить совместимый API через wrapper-функцию `_bind_text_widget_shortcuts` в `text_shortcuts.py`.
- [x] Прогнать `tests.test_text_shortcuts`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase36 (text shortcuts install split)
- [x] Вынести реализацию `install_text_shortcuts` из `text_shortcuts.py` в `text_shortcuts_install.py`.
- [x] Сохранить совместимый API через wrapper-функцию `install_text_shortcuts` в `text_shortcuts.py`.
- [x] Прогнать `tests.test_text_shortcuts`, `tests.test_app_utils_shortcuts_wrappers` и полный `unittest`.

## C.3 Phase37 (app actions lookup cache split)
- [x] Вынести cache/request-key helper-логику из `app_actions_lookup.py` в `app_actions_lookup_cache.py`.
- [x] Сохранить совместимость API через наследование `AppActionsLookupMixin(AppActionsLookupCacheMixin)`.
- [x] Прогнать `tests.test_ui_actions_service`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase38 (app actions lookup suggestions split)
- [x] Вынести suggestions helper-логику (`_load_study_no_suggestions_all`, `refresh_study_no_suggestions`) из `app_actions_lookup.py` в `app_actions_lookup_suggestions.py`.
- [x] Сохранить совместимость API через наследование `AppActionsLookupMixin(AppActionsLookupSuggestionsMixin, AppActionsLookupCacheMixin)`.
- [x] Прогнать `tests.test_ui_actions_service`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase39 (app ui profiles sections split)
- [x] Вынести section-visibility/scroll helper-логику из `app_ui_profiles.py` в `app_ui_profiles_sections.py`.
- [x] Сохранить совместимость API через наследование `AppUIProfilesMixin(AppUIProfilesSectionsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase40 (app ui profiles spinner split)
- [x] Вынести `_CircleSpinner` из `app_ui_profiles.py` в `app_ui_profiles_spinner.py`.
- [x] Сохранить совместимость поведения UI через использование `CircleSpinner` в `_build_profile_panel`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase41 (protocol editor snapshots files split)
- [x] Вынести file/json helper-логику (`_read_text_file`, `_write_text_file`, `_json_text`, collection helpers) из `protocol_editor_snapshots.py` в `protocol_editor_snapshots_files.py`.
- [x] Сохранить совместимость API через наследование `ProtocolEditorSnapshotsMixin(ProtocolEditorSnapshotsFilesMixin)`.
- [x] Прогнать `tests.test_protocol_editor`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase42 (app actions lookup scheduler split)
- [x] Вынести scheduler helper-логику (`_cancel_pending_study_lookup`, `queue_study_lookup`) из `app_actions_lookup.py` в `app_actions_lookup_scheduler.py`.
- [x] Сохранить совместимость API через наследование `AppActionsLookupMixin(..., AppActionsLookupSchedulerMixin, ...)`.
- [x] Прогнать `tests.test_ui_actions_service`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase43 (app ui profiles refresh split)
- [x] Вынести refresh helper-логику (`_set_collapsible_title`, `refresh_profile_ui`) из `app_ui_profiles.py` в `app_ui_profiles_refresh.py`.
- [x] Сохранить совместимость API через наследование `AppUIProfilesMixin(AppUIProfilesRefreshMixin, AppUIProfilesSectionsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase44 (app actions lookup caption split)
- [x] Вынести caption helper-логику (`_set_study_lookup_caption`) из `app_actions_lookup.py` в `app_actions_lookup_caption.py`.
- [x] Сохранить совместимость API через наследование `AppActionsLookupMixin(..., AppActionsLookupCaptionMixin, ...)` и экспорт patch-точек `lookup_study_row/list_study_numbers`.
- [x] Прогнать `tests.test_ui_actions_service`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase45 (app actions lookup refresh split)
- [x] Вынести `refresh_study_lookup` из `app_actions_lookup.py` в `app_actions_lookup_refresh.py`.
- [x] Сохранить совместимость patch-точек через ленивый импорт `endohelper.ui.app_actions_lookup` внутри refresh-слоя.
- [x] Прогнать `tests.test_ui_actions_service`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase46 (app ui profiles panel split)
- [x] Вынести `_build_profile_panel` из `app_ui_profiles.py` в `app_ui_profiles_panel.py`.
- [x] Сохранить совместимость API через фасад `AppUIProfilesMixin(AppUIProfilesPanelMixin, AppUIProfilesRefreshMixin, AppUIProfilesSectionsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_ui_protocol_mixin` и полный `unittest`.

## C.3 Phase47 (protocol editor snapshots capture split)
- [x] Вынести snapshot-capture слой (`_capture_snapshot`, `_push_snapshot`) из `protocol_editor_snapshots.py` в `protocol_editor_snapshots_capture.py`.
- [x] Сохранить совместимость API через фасад `ProtocolEditorSnapshotsMixin(ProtocolEditorSnapshotsCaptureMixin, ProtocolEditorSnapshotsFilesMixin)`.
- [x] Прогнать `tests.test_protocol_editor`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase48 (import preview rows split)
- [x] Вынести row/filter helper-логику (`_safe`, `selected_scopes`, `_iter_rows`) из `windows_import_preview.py` в `windows_import_preview_rows.py`.
- [x] Сохранить совместимость API через фасад `ImportPreviewWindow(ImportPreviewRowsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_menu_service` и полный `unittest`.

## C.3 Phase49 (replacements window shortcuts split)
- [x] Вынести shortcut helper-логику (`_RU_CTRL_MAP`, `_bind_ctrl_shortcuts`, `_on_ctrl_key`) из `windows_replacements.py` в `windows_replacements_shortcuts.py`.
- [x] Сохранить совместимость API через фасад `ReplacementsWindow(ReplacementsWindowShortcutsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase50 (settings hub paths split)
- [x] Вынести path-picker helper-логику (`_resolve_initial_dir`, `_pick_*`, `_open_current_path`) из `windows_settings_hub_logic.py` в `windows_settings_hub_paths.py`.
- [x] Сохранить совместимость API через наследование `SettingsHubLogicMixin(SettingsHubPathsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase51 (settings hub search split)
- [x] Вынести search/focus helper-логику (`_bind_search`, `_register_search_target`, `_search_matches`, `_focus_*`, `_on_search_changed`) из `windows_settings_hub_logic.py` в `windows_settings_hub_search.py`.
- [x] Сохранить совместимость API через наследование `SettingsHubLogicMixin(SettingsHubSearchMixin, SettingsHubPathsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase52 (settings hub validation split)
- [x] Вынести validation helper-логику (`_set_status`, `_validate_file_path`, `_validate_dir_path`, `_validate_all`) из `windows_settings_hub_logic.py` в `windows_settings_hub_validation.py`.
- [x] Сохранить совместимость API через наследование `SettingsHubLogicMixin(SettingsHubValidationMixin, SettingsHubSearchMixin, SettingsHubPathsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase53 (settings hub actions split)
- [x] Вынести action/modal helper-логику (`_run_external_action`, `*_action`, `_on_apply_clicked`, `_on_ok`, `_on_close`, `show_modal`) из `windows_settings_hub_logic.py` в `windows_settings_hub_actions.py`.
- [x] Сохранить совместимость API через наследование `SettingsHubLogicMixin(SettingsHubActionsMixin, SettingsHubValidationMixin, SettingsHubSearchMixin, SettingsHubPathsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase54 (settings hub state split)
- [x] Вынести state/apply helper-логику (`_bind_traces`, `_on_values_changed`, `_set_values`, `_collect_values`, `_is_dirty`, `_update_dirty_state`, `_apply`, `_sync_from_host`, `_update_sheet_summary`) из `windows_settings_hub_logic.py` в `windows_settings_hub_state.py`.
- [x] Сохранить совместимость API через фасад `SettingsHubLogicMixin(SettingsHubActionsMixin, SettingsHubStateMixin, SettingsHubValidationMixin, SettingsHubSearchMixin, SettingsHubPathsMixin)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase55 (import preview view split)
- [x] Вынести view/render helper-логику (`_update_summary`, `_fill_rows`, `_on_scope_changed`) из `windows_import_preview.py` в `windows_import_preview_view.py`.
- [x] Сохранить совместимость API через фасад `ImportPreviewWindow(ImportPreviewViewMixin, ImportPreviewRowsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_menu_service` и полный `unittest`.

## C.3 Phase56 (import preview actions split)
- [x] Вынести action/modal helper-логику (`_on_apply`, `_on_cancel`, `show_modal`) из `windows_import_preview.py` в `windows_import_preview_actions.py`.
- [x] Сохранить совместимость API через фасад `ImportPreviewWindow(ImportPreviewActionsMixin, ImportPreviewViewMixin, ImportPreviewRowsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_menu_service` и полный `unittest`.

## C.3 Phase57 (replacements store split)
- [x] Вынести store/helper-логику (`_load_map_to_tree`, `_load_all_to_tables`, `_tree_to_map`, `save`) из `windows_replacements.py` в `windows_replacements_store.py`.
- [x] Сохранить совместимость API через фасад `ReplacementsWindow(ReplacementsWindowStoreMixin, ReplacementsWindowShortcutsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase58 (replacements actions split)
- [x] Вынести edit-action helper-логику (`_add_or_update`, `_delete_selected`) из `windows_replacements.py` в `windows_replacements_actions.py`.
- [x] Сохранить совместимость API через фасад `ReplacementsWindow(ReplacementsWindowStoreMixin, ReplacementsWindowActionsMixin, ReplacementsWindowShortcutsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase59 (replacements view split)
- [x] Вынести view helper-логику (`_build_ui`, `_make_tab`) из `windows_replacements.py` в `windows_replacements_view.py`.
- [x] Сохранить совместимость API через фасад `ReplacementsWindow(ReplacementsWindowViewMixin, ReplacementsWindowStoreMixin, ReplacementsWindowActionsMixin, ReplacementsWindowShortcutsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase60 (import preview ui split)
- [x] Вынести UI-builder helper-логику (`_build_ui`) из `windows_import_preview.py` в `windows_import_preview_ui.py`.
- [x] Сохранить совместимость API через фасад `ImportPreviewWindow(ImportPreviewActionsMixin, ImportPreviewUIMixin, ImportPreviewViewMixin, ImportPreviewRowsMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_menu_service` и полный `unittest`.

## C.3 Phase61 (settings hub scroll split)
- [x] Вынести scroll/mousewheel helper-логику (`_bind_mousewheel_scrolling`, `_resolve_scroll_canvas`, `_on_mousewheel`) из `windows_settings_hub.py` в `windows_settings_hub_scroll.py`.
- [x] Сохранить совместимость API через фасад `SettingsHubWindow(SettingsHubScrollMixin, SettingsHubLogicMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase62 (settings hub normalize split)
- [x] Вынести value-normalize helper-логику (`_to_text`, `_to_bool`, `_normalize_values`) из `windows_settings_hub.py` в `windows_settings_hub_normalize.py`.
- [x] Сохранить совместимость API через фасад `SettingsHubWindow(SettingsHubScrollMixin, SettingsHubLogicMixin, SettingsHubNormalizeMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase63 (settings hub view split)
- [x] Вынести UI-builder helper-логику (`_build_ui`, `_build_scrollable_tab_body`, `_build_*_tab`, `_build_path_row`) из `windows_settings_hub.py` в `windows_settings_hub_view.py`.
- [x] Сохранить совместимость API через фасад `SettingsHubWindow(SettingsHubViewMixin, SettingsHubScrollMixin, SettingsHubLogicMixin, SettingsHubNormalizeMixin, tk.Toplevel)`.
- [x] Прогнать `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase64 (defaults tab view split)
- [x] Вынести UI-builder helper-логику (`_build`) из `editors/defaults_tab.py` в `editors/defaults_tab_view.py`.
- [x] Сохранить совместимость API через wrapper-метод `_build` в `DefaultsTab`.
- [x] Прогнать `tests.test_text_guard`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase65 (defaults tab helpers split)
- [x] Вынести section/options helper-логику (`_resolve_section_options`, `_selected_section`, `_vars_caption`) из `editors/defaults_tab.py` в `editors/defaults_tab_helpers.py`.
- [x] Сохранить совместимость API через wrapper-методы `DefaultsTab`.
- [x] Прогнать `tests.test_text_guard`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase66 (defaults tab state split)
- [x] Вынести state/action helper-логику (`load_file`, `save_file`, `refresh_table`, `_selected_field`, `add_row`, `delete_row`) из `editors/defaults_tab.py` в `editors/defaults_tab_state.py`.
- [x] Сохранить совместимость API через wrapper-методы `DefaultsTab`.
- [x] Прогнать `tests.test_text_guard`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase67 (defaults tab edit split)
- [x] Вынести inline-edit helper-логику (`on_double_click`) из `editors/defaults_tab.py` в `editors/defaults_tab_edit.py`.
- [x] Сохранить совместимость API через wrapper-метод `DefaultsTab.on_double_click`.
- [x] Прогнать `tests.test_text_guard`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase68 (replacements tab view split)
- [x] Вынести UI-builder helper-логику (`_build`, `_make_tab`) из `editors/replacements_tab.py` в `editors/replacements_tab_view.py`.
- [x] Сохранить совместимость API через wrapper-методы `ReplacementsTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_text_guard` и полный `unittest`.

## C.3 Phase69 (replacements tab state split)
- [x] Вынести state/store helper-логику (`_load_map_to_tree`, `_tree_to_map`, `_collect_payload`, `build_preview_text`, `load_file`, `save_file`) из `editors/replacements_tab.py` в `editors/replacements_tab_state.py`.
- [x] Сохранить совместимость API через wrapper-методы `ReplacementsTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_text_guard` и полный `unittest`.

## C.3 Phase70 (replacements tab actions split)
- [x] Вынести edit-action helper-логику (`_add_or_update`, `_delete_selected`) из `editors/replacements_tab.py` в `editors/replacements_tab_actions.py`.
- [x] Сохранить совместимость API через wrapper-методы `ReplacementsTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_text_guard` и полный `unittest`.

## C.3 Phase71 (replacements tab paths split)
- [x] Вынести path/name helper-логику (`_resolve_replacements_path`, `_file_name`) из `editors/replacements_tab.py` в `editors/replacements_tab_paths.py`.
- [x] Сохранить совместимость API через wrapper-методы `ReplacementsTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_text_guard` и полный `unittest`.

## C.3 Phase72 (defaults tab texts split)
- [x] Вынести UI-тексты `editors/defaults_tab.py` в `editors/defaults_tab_texts.py`.
- [x] Сохранить совместимость API через alias `_UI = UI_DEFAULTS_TAB`.
- [x] Прогнать `tests.test_text_guard`, `tests.test_ui_phase1_regressions` и полный `unittest`.

## C.3 Phase73 (replacements tab texts split)
- [x] Вынести UI-тексты и category-titles `editors/replacements_tab.py` в `editors/replacements_tab_texts.py`.
- [x] Сохранить совместимость API через alias `_UI = UI_REPLACEMENTS_TAB`, `_CATEGORY_TITLES = REPLACEMENTS_CATEGORY_TITLES`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_text_guard` и полный `unittest`.

## C.3 Phase74 (modules tab view split)
- [x] Вынести UI-builder helper-логику (`_build`) из `editors/modules_tab.py` в `editors/modules_tab_view.py`.
- [x] Сохранить совместимость API через wrapper-метод `_build` в `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase75 (modules tab storage split)
- [x] Вынести load/save helper-логику (`load_file`, `save_file`) из `editors/modules_tab.py` в `editors/modules_tab_storage.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase76 (modules tab texts split)
- [x] Вынести UI-тексты `editors/modules_tab.py`/`editors/modules_tab_view.py` в `editors/modules_tab_texts.py`.
- [x] Сохранить совместимость API через `ModulesTab._UI` и передачу `ui` в view-builder.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase77 (modules tab list split)
- [x] Вынести list-selection helper-логику (`_selected_key`, `_index_for_key`, `_select_list_index`, `_sync_modules_list`) из `editors/modules_tab.py` в `editors/modules_tab_list.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase78 (modules tab vars split)
- [x] Вынести vars/file-change helper-логику (`_on_module_file_selected`, `set_available_vars`) из `editors/modules_tab.py` в `editors/modules_tab_vars.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase79 (modules tab patches split)
- [x] Вынести patch-form helper-логику (`_sync_patch_form_state`, `_sync_patches_list`, `_load_patch_to_form`, `_update_current_patch_from_form`, `_on_patch_form_changed`, `on_patch_select`, `add_patch`, `delete_patch`) из `editors/modules_tab.py` в `editors/modules_tab_patches.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase80 (modules tab drafts split)
- [x] Вынести draft/select/form-reset helper-логику (`_stash_current_draft`, `on_select`, `_clear_form`) из `editors/modules_tab.py` в `editors/modules_tab_drafts.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor`, `tests.test_editor_item_drafts` и полный `unittest`.

## C.3 Phase81 (modules tab module-actions split)
- [x] Вынести module-actions helper-логику (`add_module`, `delete_module`, `_move_selected_module`) из `editors/modules_tab.py` в `editors/modules_tab_modules.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor`, `tests.test_editor_item_drafts` и полный `unittest`.

## C.3 Phase82 (modules tab current split)
- [x] Вынести current-state helper-логику (`reload_current`, `save_current`) из `editors/modules_tab.py` в `editors/modules_tab_current.py`.
- [x] Сохранить совместимость API через wrapper-методы `ModulesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor`, `tests.test_editor_item_drafts` и полный `unittest`.

## C.3 Phase83 (templates tab view split)
- [x] Вынести UI-builder helper-логику (`_build`) из `editors/templates_tab.py` в `editors/templates_tab_view.py`.
- [x] Сохранить совместимость API через wrapper-метод `_build` в `TemplatesTab`.
- [x] Прогнать `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor`, `tests.test_editor_item_drafts` и полный `unittest`.

## C.3 Phase84 (editor tab common helpers)
- [x] Вынести общие helpers file-option/list-detail/legacy-fallback из `templates_tab_helpers.py` и `modules_tab_helpers.py` в `editors/tab_common.py`.
- [x] Подключить `TemplatesTab` и helper-слои `ModulesTab` к общему pure-helper модулю без изменения пользовательского поведения.
- [x] Добавить `tests.test_tab_common` и прогнать целевые editor-tab тесты.

## C.3 Phase85 (modules tab runtime consolidation)
- [x] Собрать активный runtime/import path `ModulesTab` в `editors/modules_tab_state.py`.
- [x] Оставить прежние split helper-файлы в репозитории, но вывести их из активного import graph `modules_tab.py`.
- [x] Прогнать `tests.test_editor_item_drafts`, `tests.test_protocol_editor` и полный `unittest`.

## C.3 Phase86 (services lazy facade)
- [x] Переписать `endohelper/core/services/__init__.py` в lazy compatibility facade через `__getattr__`, `__dir__`, `TYPE_CHECKING`.
- [x] Сохранить совместимость импорта символов и submodule (`generation_service`, `bundle_common` и др.).
- [x] Добавить `tests.test_services_package` и прогнать `tests.test_models`.

## C.3 Phase87 (word ui state simplification)
- [x] Упростить `word_com_ui_print_helpers.py` через `_safe_word_get/_safe_word_set` и typed `_WordUiState`.
- [x] Переключить `template_word_com_placeholders.py` на новый snapshot/restore API без изменения поведения fill/preview/print.
- [x] Расширить `tests.test_word_com_helpers` и прогнать полный `unittest`.

## C.3 Phase88 (templates tab state consolidation)
- [x] Вынести state/action логику `TemplatesTab` в `editors/templates_tab_state.py`.
- [x] Оставить `templates_tab.py` фасадом с thin-wrapper методами без изменения draft/select/save поведения.
- [x] Прогнать `tests.test_editor_item_drafts`, `tests.test_protocol_editor`, `tests.test_ui_layout_regressions`.

## C.3 Phase89 (operation bases tab state consolidation)
- [x] Вынести list/detail state/action логику `OperationBasesTab` в `editors/operation_bases_tab_state.py`.
- [x] Сохранить совместимость unit-тестов и вызовов через wrapper-методы `OperationBasesTab`.
- [x] Прогнать `tests.test_operation_bases_tab` и связанные UI-regression тесты.

## C.3 Phase90 (ui controls and logger simplification)
- [x] Вынести operation-specific слой `app_ui_controls.py` в `app_ui_operation_controls.py` без изменения публичного `AppUIControlsMixin`.
- [x] Перевести `UILoggerMixin` на делегирование в `AppLogService` и убрать дублирующие logger-методы из `EndoHelperApp`.
- [x] Прогнать `tests.test_ui_operation_controls`, `tests.test_ui_logger_mixin`, `tests.test_ui_layout_regressions`.

## C.3 Phase91 (architecture guards)
- [x] Добавить `tests.test_architecture_guards` против возврата import fan-out в `modules_tab.py`, eager re-export в `core/services` и дублирования log-методов.
- [x] Зафиксировать новые structural split/consolidation точки (`templates_tab_state`, `operation_bases_tab_state`, `app_ui_operation_controls`) тестами формы кода.
- [x] Прогнать полный `python -m unittest discover -s tests` (`Ran 450 tests`, `OK`).

## C.3 Phase92 (protocol controller findings split)
- [x] Вынести merge/findings helper-логику `ProtocolController` в `endohelper/ui/protocol_controller_findings.py`.
- [x] Оставить `protocol_controller.py` orchestration-фасадом с тем же публичным классом `ProtocolController` и теми же test entrypoints.
- [x] Добавить structural guard на новый mixin-слой и прогнать `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_ui_phase1_regressions`, полный `unittest` (`Ran 451 tests`, `OK`).

## C.3 Phase93 (service facades consolidation)
- [x] Сократить `endohelper/core/services/protocol_service.py` до patchable facade и вынести pure-helper слой в `endohelper/core/services/protocol_service_runtime.py`.
- [x] Сократить `endohelper/core/services/bundle_common.py` до facade с совместимыми monkeypatch hooks и вынести internal path/manifest/diff/import helpers в `endohelper/core/services/bundle_common_support.py`.
- [x] Расширить `tests.test_architecture_guards` на новые service helper-модули и прогнать `tests.test_protocol_service`, `tests.test_profile_bundle_service`, полный `unittest` (`Ran 453 tests`, `OK`).

## C.3 Phase94 (findings mixin decomposition)
- [x] Сократить `endohelper/ui/protocol_controller_findings.py` до bridge-mixin слоя для sync c `_app`.
- [x] Вынести chunk/marker helper-логику в `endohelper/ui/protocol_controller_findings_chunks.py`.
- [x] Вынести replacement/diff helper-логику в `endohelper/ui/protocol_controller_findings_replacements.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, `tests.test_ui_phase1_regressions`, полный `unittest` (`Ran 455 tests`, `OK`).

## C.3 Phase95 (generator facade split)
- [x] Сократить `endohelper/core/generator.py` до совместимого facade с прежними public/private entrypoints.
- [x] Вынести column/cell mapping, row-resolution и field-building helper-логику в `endohelper/core/generator_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_generator`, `tests.test_models`, `tests.test_generation_service`, полный `unittest` (`Ran 456 tests`, `OK`).

## C.3 Phase96 (app actions generation internal refinement)
- [x] Сократить `endohelper/ui/app_actions_generation_internal.py` до compatibility facade.
- [x] Вынести mode/filename helper-логику в `endohelper/ui/app_actions_generation_mode.py`.
- [x] Вынести request/payload/replacements helper-логику в `endohelper/ui/app_actions_generation_prepare.py`.
- [x] Вынести sync generate/preview/print/fill helper-логику в `endohelper/ui/app_actions_generation_sync.py`.
- [x] Расширить `tests.test_architecture_guards`, добавить regression-test на snapshot path и прогнать полный `unittest` (`Ran 460 tests`, `OK`).

## C.3 Phase97 (ods stdlib fallback split)
- [x] Сократить `endohelper/engines/sheet_ods.py` до engine-facade с прежним публичным `OdsSheetEngine`.
- [x] Вынести stdlib fallback parser/helper-логику в `endohelper/engines/sheet_ods_stdlib.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_sheet_ods_engine`, `tests.test_sheet_service`, `tests.test_engine_registry`, полный `unittest` (`Ran 461 tests`, `OK`).

## C.3 Phase98 (protocol service runtime split)
- [x] Сократить `endohelper/core/services/protocol_service_runtime.py` до compatibility facade.
- [x] Вынести defaults/variants/assets helper-логику в `endohelper/core/services/protocol_service_runtime_common.py`.
- [x] Вынести cache/module rows/section text helper-логику в `endohelper/core/services/protocol_service_runtime_modules.py`.
- [x] Вынести conclusion alias/priority helper-логику в `endohelper/core/services/protocol_service_runtime_conclusion.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_protocol_service`, полный `unittest` (`Ran 462 tests`, `OK`).

## C.3 Phase99 (bundle support helper split)
- [x] Сократить `endohelper/core/services/bundle_common_support.py` до compatibility facade.
- [x] Вынести transaction/path/manifest helper-логику в `endohelper/core/services/bundle_common_support_core.py`.
- [x] Вынести diff/signature helper-логику в `endohelper/core/services/bundle_common_support_diff.py`.
- [x] Вынести JSON merge/import/text restore helper-логику в `endohelper/core/services/bundle_common_support_import.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_profile_bundle_service`, полный `unittest` (`Ran 463 tests`, `OK`).

## C.3 Phase100 (findings chunks helper split)
- [x] Сократить `endohelper/ui/protocol_controller_findings_chunks.py` до compatibility facade.
- [x] Вынести base chunk split/merge/remove helper-логику в `endohelper/ui/protocol_controller_findings_chunks_base.py`.
- [x] Вынести marker encode/insert/revert helper-логику в `endohelper/ui/protocol_controller_findings_chunks_markers.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, полный `unittest` (`Ran 465 tests`, `OK`).

## C.3 Phase101 (settings hub view tabs split)
- [x] Сократить `endohelper/ui/windows_settings_hub_view.py` до shell/scroll/path-row фасада.
- [x] Вынести tab-builder helper-логику в `endohelper/ui/windows_settings_hub_view_tabs.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_phase1_regressions`, полный `unittest`.

## C.3 Phase102 (word com engine facade split)
- [x] Сократить `endohelper/engines/template_word_com_placeholders.py` до compatibility facade с сохранением patchable helper-имен.
- [x] Вынести runtime-методы `WordComPlaceholderEngine` в `endohelper/engines/template_word_com_engine_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_word_com_helpers`, `tests.test_word_engine`, `tests.test_engine_registry`, `tests.test_ui_actions_service`, полный `unittest`.

## C.3 Phase103 (bundle common runtime split)
- [x] Сократить `endohelper/core/services/bundle_common.py` до facade с dataclass/patch-hook слоем.
- [x] Вынести export/preview/import runtime-логику в `endohelper/core/services/bundle_common_export_runtime.py`, `endohelper/core/services/bundle_common_preview_runtime.py`, `endohelper/core/services/bundle_common_import_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_profile_bundle_service`, `tests.test_services_package`, `tests.test_models`, полный `unittest`.

## C.3 Phase104 (operation controls mixin split)
- [x] Сократить `endohelper/ui/app_ui_operation_controls.py` до compatibility facade.
- [x] Вынести operation state/text helpers в `endohelper/ui/app_ui_operation_controls_base.py` и visibility-логику в `endohelper/ui/app_ui_operation_controls_visibility.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_operation_controls`, `tests.test_ui_layout_regressions`, `tests.test_ui_phase1_regressions`, полный `unittest`.

## C.3 Phase105 (generator runtime helper split)
- [x] Сократить `endohelper/core/generator_runtime.py` до compatibility helper-facade.
- [x] Вынести column/cell helper-логику в `endohelper/core/generator_runtime_cells.py`, row/replacements helper-логику в `endohelper/core/generator_runtime_rows.py`, prepare/field-building helper-логику в `endohelper/core/generator_runtime_prepare.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_generator`, `tests.test_generation_service`, `tests.test_models`, `tests.test_services_package`, полный `unittest`.

## C.3 Phase106 (protocol runtime mixin split)
- [x] Сократить `endohelper/ui/protocol_runtime.py` до compatibility facade с сохранением patchable entrypoint `build_protocol_conclusion_text`.
- [x] Вынести manual override helper-логику в `endohelper/ui/protocol_runtime_manual.py`.
- [x] Вынести conclusion/module-selection/runtime helper-логику в `endohelper/ui/protocol_runtime_conclusion.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, `tests.test_ui_phase1_regressions`, полный `unittest`.

## C.3 Phase107 (generation service runtime split)
- [x] Сократить `endohelper/core/services/generation_service.py` до facade с сохранением patchable alias-имён (`prepare_word_fields`, `lookup_study_row_data`, `get_sheet_engine`).
- [x] Вынести service helper-логику в `endohelper/core/services/generation_service_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_generation_service`, `tests.test_services_package`, `tests.test_models`, полный `unittest`.

## C.3 Phase108 (settings hub state split)
- [x] Сократить `endohelper/ui/windows_settings_hub_state.py` до compatibility facade.
- [x] Вынести form-state/apply helper-логику в `endohelper/ui/windows_settings_hub_state_values.py`.
- [x] Вынести operation-source helper-логику в `endohelper/ui/windows_settings_hub_state_operation.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_phase1_regressions`, `tests.test_ui_layout_regressions`, полный `unittest`.

## C.3 Phase109 (protocol panel split)
- [x] Сократить `endohelper/ui/app_ui_protocol_panel.py` до compatibility facade.
- [x] Вынести helper/runtime логику в `endohelper/ui/app_ui_protocol_panel_base.py`.
- [x] Вынести UI-builder логику в `endohelper/ui/app_ui_protocol_panel_view.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_operation_controls`, `tests.test_encoding_hygiene`, `tests.test_ui_layout_regressions`, полный `unittest`.

## C.3 Phase110 (operation service runtime split)
- [x] Сократить `endohelper/core/services/operation_service.py` до facade.
- [x] Вынести operation bases/time/field-building helper-логику в `endohelper/core/services/operation_service_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_operation_service`, `tests.test_operation_bases_tab`, `tests.test_models`, полный `unittest`.

## C.3 Phase111 (app ui controls split)
- [x] Сократить `endohelper/ui/app_ui_controls.py` до совместимого фасада.
- [x] Вынести `_build_run_panel`, `_attach_tooltip`, `focus_study_no` в `endohelper/ui/app_ui_controls_run_panel.py`.
- [x] Вынести `_build_protocol_header` в `endohelper/ui/app_ui_controls_header.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_ui_operation_controls`, `tests.test_ui_phase1_regressions`, `tests.test_ui_layout_regressions`, полный `unittest`.

## C.3 Phase112 (findings chunk markers split)
- [x] Сократить `endohelper/ui/protocol_controller_findings_chunks_markers.py` до compatibility facade.
- [x] Вынести marker encode/decode и low-level chunk matching в `endohelper/ui/protocol_controller_findings_chunks_markers_codec.py`.
- [x] Вынести insert/remove/apply/revert helper-логику в `endohelper/ui/protocol_controller_findings_chunks_markers_runtime.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, полный `unittest`.

## C.3 Phase113 (profile service split)
- [x] Сократить `endohelper/core/services/profile_service.py` до facade с типами и re-export helper-функций.
- [x] Вынести profile normalization/lookup и section-file resolution в `endohelper/core/services/profile_service_specs.py`.
- [x] Вынести path/migration/storage helper-логику в `endohelper/core/services/profile_service_paths.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_profile_service`, `tests.test_models`, полный `unittest`.

## C.3 Phase114 (templates tab shell cleanup)
- [x] Сократить `endohelper/ui/editors/templates_tab.py` до thin shell-класса с UI wiring и wrapper-методами.
- [x] Вынести owner/path/file-default helper-логику в `endohelper/ui/editors/templates_tab_runtime.py`.
- [x] Сохранить совместимые методы `TemplatesTab` без изменения draft/select/save поведения.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_editor_item_drafts`, `tests.test_protocol_editor`, `tests.test_ui_layout_regressions`, полный `unittest`.

## C.3 Safe Hotspots Completion
- [x] Завершить safe-hotspot цикл на границе без удаления legacy `modules_tab_*` shard-файлов.
- [x] Не заходить в новый цикл дробления `endohelper/ui/editors/modules_tab_state.py`.
- [x] Зафиксировать финальный baseline: `python -m unittest discover -s tests` -> `Ran 483 tests`, `OK`.

## C.4 Phase115 (modules tab state split)
- [x] Сократить `endohelper/ui/editors/modules_tab_state.py` до compatibility facade с re-export state/action helper-функций.
- [x] Вынести patch form/list helper-логику в `endohelper/ui/editors/modules_tab_state_patches.py`.
- [x] Вынести current module draft/select/save/order helper-логику в `endohelper/ui/editors/modules_tab_state_modules.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_modules_tab_helpers`, `tests.test_editor_item_drafts`, `tests.test_protocol_editor`, полный `unittest`.

## C.4 Phase116 (modules tab legacy shard removal)
- [x] Проверить отсутствие импортов на legacy `modules_tab_current/drafts/list/modules/patches/vars.py`.
- [x] Удалить неактивные legacy `modules_tab_*` shard-файлы из репозитория.
- [x] Прогнать `tests.test_modules_tab_helpers`, `tests.test_editor_item_drafts`, `tests.test_protocol_editor`, `tests.test_architecture_guards`, полный `unittest`.

## C.4 Phase117 (app state runtime split)
- [x] Сократить `endohelper/ui/app_state_runtime.py` до compatibility facade.
- [x] Вынести reset/apply helper-логику в `endohelper/ui/app_state_runtime_apply.py`.
- [x] Вынести orchestration логики `switch_profile` в `endohelper/ui/app_state_runtime_switch.py`.
- [x] Расширить `tests.test_architecture_guards`, добавить runtime-тест для `switch_profile` и прогнать профильные UI-state тесты и полный `unittest`.

## C.4 Phase118 (app state init split)
- [x] Сократить `endohelper/ui/app_state_init.py` до compatibility facade.
- [x] Вынести path/flags/sheet vars helper-логику в `endohelper/ui/app_state_init_vars.py`.
- [x] Вынести orchestration `init_state` и runtime/container defaults в `endohelper/ui/app_state_init_runtime.py`.
- [x] Расширить `tests.test_architecture_guards`, добавить runtime-тест для `init_state` и прогнать профильные UI-state тесты и полный `unittest`.

## C.4 Phase119 (app state profile meta split)
- [x] Сократить `endohelper/ui/app_state_profile_meta.py` до compatibility facade.
- [x] Вынести geometry helper-логику в `endohelper/ui/app_state_profile_meta_geometry.py`.
- [x] Вынести profile/sections/title/placeholders helper-логику в `endohelper/ui/app_state_profile_meta_sections.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать профильные UI-state тесты и полный `unittest`.

## C.4 Phase120 (app state storage split)
- [x] Сократить `endohelper/ui/app_state_storage.py` до compatibility facade.
- [x] Вынести migrate helper-логику в `endohelper/ui/app_state_storage_migrate.py`.
- [x] Вынести profile paths/texts-dir/settings helper-логику в `endohelper/ui/app_state_storage_paths.py`.
- [x] Расширить `tests.test_architecture_guards`, добавить runtime-тест для configured `texts_dir` и прогнать профильные UI-state тесты и полный `unittest`.

## C.4 Phase121 (protocol editor profile split)
- [x] Сократить `endohelper/ui/protocol_editor_profile.py` до compatibility facade.
- [x] Вынести resolve helper-логику в `endohelper/ui/protocol_editor_profile_resolve.py`.
- [x] Вынести orchestration profile switch логики в `endohelper/ui/protocol_editor_profile_switch.py`.
- [x] Расширить `tests.test_architecture_guards` и прогнать `tests.test_protocol_editor`, профильные UI regression tests и полный `unittest`.


## C.4 Phase122 (protocol editor preview split)
- [x] Reduce `endohelper/ui/protocol_editor_preview.py` to a compatibility facade.
- [x] Move source collection helper logic to `endohelper/ui/protocol_editor_preview_sources.py`.
- [x] Move render and refresh helper logic to `endohelper/ui/protocol_editor_preview_render.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_protocol_editor`, profile UI regression tests, and full `unittest`.

## C.4 Phase123 (app actions generation public split)
- [x] Reduce `endohelper/ui/app_actions_generation.py` to a compatibility facade.
- [x] Move `preview/print_last` orchestration to `endohelper/ui/app_actions_generation_preview.py`.
- [x] Move `generate/generate_batch` orchestration to `endohelper/ui/app_actions_generation_generate.py`.
- [x] Extend `tests.test_architecture_guards`, add async regression coverage for `generate/preview`, and run full `unittest`.

## C.4 Phase124 (findings replacements helper split)
- [x] Reduce `endohelper/ui/protocol_controller_findings_replacements.py` to a compatibility facade.
- [x] Move diff and pair helper logic to `endohelper/ui/protocol_controller_findings_replacements_diff.py`.
- [x] Move apply and anchor replacement helper logic to `endohelper/ui/protocol_controller_findings_replacements_apply.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, and full `unittest`.

## C.4 Phase125 (settings hub operation state split)
- [x] Reduce `endohelper/ui/windows_settings_hub_state_operation.py` to a compatibility facade.
- [x] Move list and select helper logic to `endohelper/ui/windows_settings_hub_state_operation_list.py`.
- [x] Move stash, edit, default, and column-mapping helper logic to `endohelper/ui/windows_settings_hub_state_operation_edit.py`.
- [x] Extend `tests.test_architecture_guards` and run settings-window UI regression tests plus full `unittest`.

## C.4 Phase126 (endo helper app bridge split)
- [x] Reduce `endohelper/ui/app.py` to a composition-root facade with lifecycle logic.
- [x] Move actions, menu, and state delegate helper logic to `endohelper/ui/app_actions_bridge.py`, `endohelper/ui/app_menu_bridge.py`, and `endohelper/ui/app_state_bridge.py`.
- [x] Extend `tests.test_architecture_guards` and run full `unittest`.

## C.4 Phase127 (generation service runtime split)
- [x] Reduce `endohelper/core/services/generation_service_runtime.py` to a compatibility facade.
- [x] Move request and prepare helper logic to `endohelper/core/services/generation_service_runtime_prepare.py`.
- [x] Move study lookup helper logic to `endohelper/core/services/generation_service_runtime_lookup.py`.
- [x] Move batch and open-last helper logic to `endohelper/core/services/generation_service_runtime_batch.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_generation_service`, `tests.test_ui_actions_service`, and full `unittest`.

## C.4 Phase128 (protocol service api split)
- [x] Reduce `endohelper/core/services/protocol_service.py` to a compatible facade with monkeypatch-sensitive wrappers.
- [x] Move dataclass and constants asset API to `endohelper/core/services/protocol_service_assets_api.py`.
- [x] Move module and cache helper logic to `endohelper/core/services/protocol_service_modules_api.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_protocol_service`, `tests.test_models`, and `tests.test_services_package`.

## C.4 Phase129 (findings marker runtime split)
- [x] Reduce `endohelper/ui/protocol_controller_findings_chunks_markers_runtime.py` to a compatibility facade.
- [x] Move insert and apply helper logic to `endohelper/ui/protocol_controller_findings_chunks_markers_runtime_insert.py`.
- [x] Move cleanup and revert helper logic to `endohelper/ui/protocol_controller_findings_chunks_markers_runtime_cleanup.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_protocol_controller`, `tests.test_ui_protocol_mixin`, `tests.test_protocol_editor`, and full `unittest`.

## C.4 Phase130 (menu service facade split)
- [x] Reduce `endohelper/core/services/menu_service.py` to a compatibility facade.
- [x] Move path picker helper logic to `endohelper/core/services/menu_service_paths.py`.
- [x] Move settings payload, log message, and column mapping helper logic to `endohelper/core/services/menu_service_settings.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_menu_service`, `tests.test_ui_phase1_regressions`, and `tests.test_encoding_hygiene`.

## C.4 Phase131 (protocol panel view split)
- [x] Reduce `endohelper/ui/app_ui_protocol_panel_view.py` to a compatibility facade.
- [x] Move protocol section builder and base visibility logic to `endohelper/ui/app_ui_protocol_panel_sections.py`.
- [x] Move conclusion and footer hint helper logic to `endohelper/ui/app_ui_protocol_panel_conclusion.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_ui_layout_regressions`, `tests.test_ui_phase1_regressions`, `tests.test_protocol_editor`, and `tests.test_encoding_hygiene`.

## C.4 Phase132 (modules tab state modules split)
- [x] Reduce `endohelper/ui/editors/modules_tab_state_modules.py` to a compatibility facade.
- [x] Move draft/select/reload logic to `endohelper/ui/editors/modules_tab_state_modules_drafts.py`.
- [x] Move save/add/delete/reorder logic to `endohelper/ui/editors/modules_tab_state_modules_mutations.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_editor_item_drafts`, `tests.test_modules_tab_helpers`, and `tests.test_protocol_editor`.

## C.4 Phase133 (bundle common facade split)
- [x] Reduce `endohelper/core/services/bundle_common.py` to a compatibility facade.
- [x] Move bundle dataclasses and constants to `endohelper/core/services/bundle_common_models.py`.
- [x] Move manifest and normalization wrapper logic to `endohelper/core/services/bundle_common_manifest_api.py`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_profile_bundle_service`, `tests.test_services_package`, and `tests.test_models`.

## C.4 Phase134 (word com path helper split)
- [x] Keep `endohelper/engines/template_word_com_placeholders.py` patch-compatible while moving path/preview helper logic to `endohelper/engines/template_word_com_paths.py`.
- [x] Preserve monkeypatch-sensitive aliases such as `_prepare_fill_paths`, `_prepare_preview_output_path`, `_save_document`, `_maybe_short_path`.
- [x] Extend `tests.test_architecture_guards` and run `tests.test_word_com_helpers`, `tests.test_engine_registry`, and full `unittest`.

## C.4 Current Baseline
- [x] `python -m unittest discover -s tests` -> `Ran 523 tests`, `OK` (2026-03-12).
