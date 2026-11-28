
$ErrorActionPreference = "Stop"

$Proyecto = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Proyecto ".venv\Scripts\python.exe"
$Auditor = "$HOME\turtly_audit_env\Scripts\python.exe"
$Dependencias = Join-Path $Proyecto ".venv\Lib\site-packages"

if (-not (Test-Path $Python)) {
    throw "No se encontro el entorno virtual de Turtly."
}

if (-not (Test-Path $Auditor)) {
    throw "No se encontro el entorno de auditoria."
}

$Anterior = $env:PIPAPI_PYTHON_LOCATION

try {

    Write-Host "`n=== VERSION DE PYTHON ===" -ForegroundColor Cyan

    & $Python --version

    Write-Host "`n=== COMPATIBILIDAD ===" -ForegroundColor Cyan

    & $Python -m pip check

    if ($LASTEXITCODE -ne 0) {
        throw "Se detectaron dependencias incompatibles."
    }

    Write-Host "`n=== VULNERABILIDADES ===" -ForegroundColor Cyan

    $env:PIPAPI_PYTHON_LOCATION = $Python

    & $Auditor -m pip_audit --path $Dependencias

    if ($LASTEXITCODE -ne 0) {
        throw "La auditoria no fue superada."
    }

    Write-Host "`n=== DEPENDENCIAS DESACTUALIZADAS ===" -ForegroundColor Cyan

    & $Python -m pip list --outdated

    if ($LASTEXITCODE -ne 0) {
        throw "No se pudieron consultar las actualizaciones."
    }

    Write-Host "`nAUDITORIA COMPLETADA" -ForegroundColor Green

} finally {

    $env:PIPAPI_PYTHON_LOCATION = $Anterior

}
