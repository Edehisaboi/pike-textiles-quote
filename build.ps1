Set-Location $PSScriptRoot

.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --name PikeQuote `
    --distpath . --workpath build --specpath build `
    --add-data "..\app\templates;app\templates" `
    --add-data "..\app\static;app\static" `
    main.py
if ($LASTEXITCODE -ne 0) { Write-Error "PyInstaller failed"; exit 1 }
Remove-Item -Recurse -Force build
