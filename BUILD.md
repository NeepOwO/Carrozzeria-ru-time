# Сборка R7E для RZ501 и RZ22

> [!WARNING]
> **Всё делаете на свой страх и риск. Автор ответственности не несёт.** Возможны потеря настроек, перезагрузки и полный отказ магнитолы. Наличие резервной копии не гарантирует восстановление.
>
> **Обновление может начаться сразу после подключения USB.** Сохраните заводскую копию отдельно. До установки убедитесь, что знаете способ восстановления своей ревизии.

| Магнитола | Заводская версия | Готовая прошивка | Проверка |
| --- | --- | --- | --- |
| AVIC-RZ501 | `0x04011000` | [R7E · ZIP](https://github.com/NeepOwO/Carrozzeria-ru-time/releases/download/r7e/AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip) | Проверена на магнитоле |
| AVIC-RZ22 | V2.001 · `0x02001000` | [R7E · тестовый ZIP](https://github.com/NeepOwO/Carrozzeria-ru-time/releases/download/rz22-r7e-test/AVIC-RZ22-V2.001-RU-R7E-EXPERIMENTAL.zip) | Только на ПК, на магнитоле не проверена |

## Из своей заводской копии

[Скачайте Carrozzeria_RU_Time.py](https://github.com/NeepOwO/Carrozzeria-ru-time/releases/download/r7e/Carrozzeria_RU_Time.py). Запустите двойным щелчком в Windows с Python 3.11+ и Tkinter. Выберите исходный ZIP с NAVIVUP в корне или саму папку NAVIVUP. Сохраните новый ZIP на компьютере. [Установка](INSTALL.md) выполняется отдельно.

Скрипт работает без интернета. Он выбирает профиль по размеру PRG и сверяет пути, размеры и SHA-256 всех файлов до применения изменений. Посторонние файлы за пределами NAVIVUP в ZIP игнорируются. При несовпадении хотя бы одного файла сборка прерывается. Используйте неизменённую заводскую копию. Старый make_r7e.py поддерживает только RZ501.

~~~powershell
py Carrozzeria_RU_Time.py --check-only .\original\NAVIVUP
py Carrozzeria_RU_Time.py .\original.zip -o .\R7E.zip
~~~

## SHA-256 опубликованных файлов

~~~text
5cacb659c69f54bb6e7f0e8c48b2b4eeb165cd88e72183eb56523bccc9c1ba8e  Carrozzeria_RU_Time.py
33ca040f49ddfc047a25c4a3c36e30e8b895a4ebeb83078282f800a33ef696d3  AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip
840e8dbf29fbd2a7bc1a6510d75a77a02ce29e0f7435ce0c36fe0c03dd2820b1  AVIC-RZ22-V2.001-RU-R7E-EXPERIMENTAL.zip
~~~

Дата и сжатие могут изменить хеш локального ZIP. Сверяются все файлы внутри по спискам [RZ501](sha256.txt) и [RZ22](rz22-sha256.txt).

## Сборка из кода проекта · RZ501


### 1. Подготовьте компьютер

Проверенная среда — Windows x64, CPython 3.14.0, Capstone 5.0.9, системные makecab.exe и expand.exe. Для временных файлов оставьте не менее 2 ГиБ на диске TEMP и около 500 МБ в папке проекта сверх размера самой выгрузки. Сборка не записывает данные на USB.

Откройте PowerShell. Скачайте именно текущую ветку main. Архив Source code в старом теге релиза может содержать только документацию.

~~~powershell
git clone https://github.com/NeepOwO/Carrozzeria-ru-time.git
Set-Location Carrozzeria-ru-time
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tools\requirements.txt
Get-Command makecab.exe, expand.exe
~~~

Без Git можно [скачать main в ZIP](https://github.com/NeepOwO/Carrozzeria-ru-time/archive/refs/heads/main.zip), распаковать и открыть PowerShell в каталоге с README.md. Начните с команды создания .venv.

### 2. Проверьте заводскую копию

Нужны все 56 файлов **исходного** пакета. Один PS140PLT.PRG или уже модифицированная R7E не подойдут. Получение выгрузки с устройства в сборщик не входит. Заводской пакет в репозитории отсутствует.

Укажите свой путь к NAVIVUP. Внутри ожидаются AVICRZ09, подкаталоги APL и PLATFORM, файлы PS140APL.VER и PS140PLT.VER.

~~~powershell
$source = 'C:\Pioneer\original\NAVIVUP'
.\.venv\Scripts\python.exe tools\build.py --check-only $source
~~~

Ожидаемый результат — **AVIC-RZ501 factory base verified: 56/56**. [Эталонные суммы заводских файлов](tools/sha256.txt) отличаются от [сумм готовой R7E](sha256.txt). При несовпадении проверьте выбранную папку, модель и версию. Не заменяйте эталонные суммы своими.

### 3. Соберите пакет

~~~powershell
.\.venv\Scripts\python.exe tools\build.py $source
~~~

При успехе появится строка **R7E verified: 56/56 files match the release** и файл в папке **out**.

~~~text
out/AVIC-RZ501-Pioneer-RU-R7E-ZONES-TEST.zip
~~~

Сборщик не перезаписывает готовый архив. Перед повторным запуском переместите его в отдельную папку. Дата упаковки может изменить SHA-256 всего ZIP. Проверка сравнивает содержимое каждого из 56 файлов с релизом. Хеш ZIP из таблицы выше применим к архиву, скачанному из Releases.

## 4. Что меняет сборщик

1. [build.py](tools/build.py) сверяет пути и SHA-256. Временная копия заводского пакета изолирована от исходника. Программа запускает следующие этапы внутри неё.
2. [restore.py](tools/restore.py) применяет [подготовленные блоки изменений](tools/patches/) для R4 и R6. R4 даёт основу со штатными картинками и изменёнными шрифтами. Из R6 берутся русская база и разметка. Это промежуточные файлы для ПК. Устанавливать их на магнитолу по очереди не требуется.
3. [prepare.py](tools/prepare.py) извлекает initDB.dat и layoutCreators.dat из заводского образа и R6. [Словарь](tools/ru/r6/translations.csv) и [замеры](tools/ru/r6/width.csv) показывают решения по переводу. Готовые изменения уже входят в блоки. Редактирование CSV не изменит сборку автоматически.
4. [universal.py](tools/universal.py) формирует меню городов. [r7a.py](tools/r7a.py) рассчитывает местный час, обрабатывает выбор и хранение пояса. [r7b.py](tools/r7b.py) и [r7c.py](tools/r7c.py) подключают касания в меню и на карте. [r7e.py](tools/r7e.py) завершает правку кода SH-4. Имена модулей отражают порядок разработки.
5. [build_r7e.py](tools/build_r7e.py) пересчитывает контрольные суммы и версии, проверяет изображения, исполняет [тесты](tools/r7ctest.py) и упаковывает NAVIVUP. Сообщение «R7C regression detected» в ходе теста ожидаемо. Оно означает, что проверка распознала заведомо неверный образец до исправления.
6. Итоговый архив попадает в out только после сверки с эталоном. Для установки используйте [инструкцию](INSTALL.md).

## Сборка из кода проекта · RZ22 V2.001

Для этого способа нужны среда из шага 1, две распакованные заводские папки NAVIVUP и ZIP R7E для RZ501. Из RZ501 берутся переводы, шрифты и проверенный код часов. Для обычной сборки обновлятором достаточно своей копии RZ22.

~~~powershell
.\.venv\Scripts\python.exe tools\build_rz22.py .\RZ22\NAVIVUP .\RZ501\NAVIVUP .\R7E-501.zip .\R7E-22.zip
~~~

[Сборщик](tools/build_rz22.py) сверяет входные файлы и запускает [перенос](tools/rz22_port.py) во временной папке. Он пересобирает таблицы и разметку RZ22, привязывает функции часов к её импортам и проверяет код в симуляции. Ожидается `RZ22 experimental verified 65/65`. Проверка не подтверждает запуск на устройстве.

## Как собрать сам обновлятор

[Генератор](tools/pack_multi.py) заполняет [шаблон](tools/multi_template.py) изменёнными блоками двух проверенных пар. Запускайте из корня проекта. Укажите два заводских каталога и соответствующие готовые ZIP.

~~~powershell
py tools\pack_multi.py .\RZ501\NAVIVUP .\R7E-501.zip .\RZ22\NAVIVUP .\R7E-22.zip .\Carrozzeria_RU_Time.py
~~~

## Если сборка остановилась

| Сообщение | Что проверить |
| --- | --- |
| Wrong factory files | Выбран ли сам NAVIVUP. Внутри не должно быть дополнительной вложенной папки NAVIVUP. |
| Factory SHA-256 mismatch | Сверьте указанный файл с резервной копией. Для другой ревизии составьте отчёт по PORTING.md. |
| Compression mismatch | Воспроизведение промежуточных ZIP зависит от реализации zlib. Проверены CPython 3.14.0 для Windows и zlib 1.3.1.zlib-ng. |
| R7E mismatch | Результат отличается от релиза. Не переносите его на флешку. |

Для разработки собственных вариантов сохранена [история исходных инструментов](https://github.com/NeepOwO/Carrozzeria-ru-time/tree/development). Старые сценарии USB привязаны к конкретному диску и могут удалять данные. Для сборки R7E они не нужны.
