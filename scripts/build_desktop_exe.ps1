# Build WorldSteelTribune_Mailer.exe for Windows Desktop
$ErrorActionPreference = "Stop"

pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "WorldSteelTribune_Mailer" `
    --hidden-import "win32com.client" `
    --hidden-import "pythoncom" `
    --hidden-import "pywintypes" `
    --hidden-import "dotenv" `
    desktop_app.py

Write-Host "`nBuild completed: dist\WorldSteelTribune_Mailer.exe" -ForegroundColor Green
