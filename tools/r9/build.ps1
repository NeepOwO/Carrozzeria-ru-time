$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$renderer=Join-Path $env:LOCALAPPDATA 'ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-win64'
if(!(Test-Path "$renderer/chrome-headless-shell.exe")){throw 'Run python -m playwright install --only-shell chromium'}
$src=New-Item -ItemType Directory -Force build/r9b_src
Copy-Item ../r9b/*.py $src.FullName -Force
Copy-Item backend.py,wizard.py,engine.py $src.FullName -Force
python -m PyInstaller --noconfirm --onefile --windowed --name Carrozzeria-R9B --icon NONE --add-data "profiles.bin;." --add-data "legacy501.txt;." --add-data "legacy22.txt;." --add-data "501.out;." --add-data "r9.json;." --add-data "r9b.json;." --add-data "radio.png;." --add-data "../r9a/pages.lzx;." --add-data "../r9b/screen.html;." --add-data "$renderer;renderer" --collect-all capstone --exclude-module tkinter --exclude-module numpy --exclude-module matplotlib --exclude-module PySide6 build/r9b_src/wizard.py *> compile.log
Get-Content compile.log -Tail 6
if ($LASTEXITCODE -ne 0){throw 'PyInstaller failed'}
$proc=Start-Process -FilePath "$PWD/dist/Carrozzeria-R9B.exe" -ArgumentList '--check-app' -PassThru -Wait -WindowStyle Hidden
if ($proc.ExitCode -ne 0){throw 'GUI test failed'}
