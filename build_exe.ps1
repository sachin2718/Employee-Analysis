$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
$outputDirectory = Join-Path $projectRoot "dist_rebuilt"

if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Project virtual environment not found. Create it and install requirements.txt first."
}

Push-Location $projectRoot
try {
    & $pythonExe -c "import PyInstaller" 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $pythonExe -m pip install pyinstaller
        if ($LASTEXITCODE -ne 0) {
            throw "Could not install PyInstaller. Check network access and retry."
        }
    }

    & $pythonExe -m PyInstaller `
        --noconfirm `
        --onedir `
        --noconsole `
        --distpath $outputDirectory `
        --name EmployeeInsights `
        --paths . `
        --collect-all streamlit `
        --collect-all plotly `
        --collect-all altair `
        --add-data "dashboard;dashboard" `
        --add-data "src;src" `
        --add-data ".streamlit;.streamlit" `
        launch_exe.py
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed. See the build output above."
    }

    Write-Output "Built: $outputDirectory\EmployeeInsights\EmployeeInsights.exe"
    Write-Output "Copy the complete dist_rebuilt\EmployeeInsights folder when sharing the app."
}
finally {
    Pop-Location
}
