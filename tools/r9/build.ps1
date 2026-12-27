python -m PyInstaller --noconfirm --onefile --windowed --name Carrozzeria-R9 --icon NONE --add-data "profiles.bin;." --add-data "legacy501.txt;." --add-data "legacy22.txt;." --add-data "501.out;." --add-data "r9.json;." --add-data "radio.png;." --exclude-module tkinter --exclude-module numpy --exclude-module matplotlib --exclude-module PySide6 wizard.py *> compile.log
if ($LASTEXITCODE -eq 0) { $proc=Start-Process -FilePath "$PWD/dist/Carrozzeria-R9.exe" -ArgumentList '--check-app' -PassThru -Wait -WindowStyle Hidden; $proc.ExitCode }
Get-Content compile.log -Tail 6
