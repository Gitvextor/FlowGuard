param(
    [string]$Python = "python",
    [string]$OutputRoot = "D:\jianglingtian\flowguard\release"
)
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$env:PYINSTALLER_CONFIG_DIR = Join-Path $OutputRoot "cache"
$env:QT_QPA_PLATFORM = "offscreen"
& $Python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed; build stopped." }
Remove-Item Env:QT_QPA_PLATFORM
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null
$iconPath = Join-Path $OutputRoot "FlowGuard.ico"
& $Python scripts/package_metadata.py --icon $iconPath
if ($LASTEXITCODE -ne 0) { throw "Icon creation failed." }
& $Python -m PyInstaller --noconfirm --clean --windowed --onedir --name FlowGuard --icon $iconPath --distpath (Join-Path $OutputRoot "dist") --workpath (Join-Path $OutputRoot "build") --specpath $OutputRoot --add-data "$projectRoot/app/ui/farm_art;app/ui/farm_art" --hidden-import google.genai --hidden-import win32timezone --exclude-module tkinter --exclude-module PyQt6.QtWebEngineCore --exclude-module PyQt6.QtWebEngineWidgets main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }
$bundle = Join-Path $OutputRoot "dist\FlowGuard"
Copy-Item -LiteralPath "README.md","LICENSE","THIRD_PARTY_NOTICES.md","docs\WINDOWS-README.txt",".env.example" -Destination $bundle
Copy-Item -LiteralPath "docs" -Destination $bundle -Recurse -Force
Copy-Item -LiteralPath "third_party\INA\LICENSE" -Destination (Join-Path $bundle "INA-LICENSE.txt")
& $Python scripts/package_metadata.py --licenses (Join-Path $bundle "dependency-licenses")
if ($LASTEXITCODE -ne 0) { throw "Dependency notices failed." }
Set-Content -LiteralPath (Join-Path $bundle "Classroom-Demo.cmd") -Encoding ASCII -Value '@start "" "%~dp0FlowGuard.exe" --demo'
Write-Output "BUILD COMPLETE: $bundle\FlowGuard.exe"
