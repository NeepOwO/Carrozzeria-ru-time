# Сборка R9 и мастера

> [!WARNING]
> **Всё делаете на свой страх и риск. Автор ответственности не несёт.** Возможны потеря настроек, перезагрузки и полный отказ магнитолы. Наличие резервной копии не гарантирует восстановление.
>
> **Обновление может начаться сразу после подключения USB.** Сохраните заводскую копию отдельно. До установки убедитесь, что знаете способ восстановления своей ревизии.

## AVIC-RZ501 R9B TEST

[Сборка, макет и автоматические проверки](tools/r9b/README.md) · [Установка готового ZIP](INSTALL.md) · [Правила выпуска](AGENTS.md)

Мастер R9B запускает сборщик и приёмку из tools/r9b для RZ501. В сборку EXE входят Playwright и Chromium Headless Shell. Профили остальных моделей остаются на R8.

## Windows x64

Использовались Python 3.14 и PowerShell. В каталоге `tools/r9` выполните команды ниже. Сохраните [автономный обновлятор R8](https://github.com/NeepOwO/Carrozzeria-ru-time/releases/download/r8-test/Carrozzeria_R8.py) в родительской папке tools. Скрипт prep.py сверяет SHA-256 перед извлечением кода и профилей.

```powershell
python -m pip install -r requirements.txt
python -m playwright install --only-shell chromium
python prep.py ../Carrozzeria_R8.py
python wizard.py
```

Для сборки EXE запустите `./build.ps1`. Результат появится в `dist/Carrozzeria-R9B.exe`. Встроенная проверка `--check-app` загружает профили, оба языка и графику. Запускать её можно отдельно.

[Сборка R8](BUILD-R8.md) · [Сборка R7E](BUILD-R7E.md) · [Другие модели](PORTING.md)

Проверка EXE без доступа к USB выполняется командой `dist/Carrozzeria-R9B.exe --check-build путь_к_копии новый_каталог`. Дождитесь файла PASS.txt или FAIL.txt. При успехе сохраняются исходный комплект, готовый ZIP и отчёт с макетом.
