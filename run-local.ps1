# Local SQLite demo (for Docker / PostgreSQL deployment, use README.md).
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
$env:DATABASE_URL = 'sqlite:///demo.sqlite'
$env:ML_API_URL = 'http://127.0.0.1:8000'
$env:MODEL_DIR = 'artifacts'
$env:SECRET_KEY = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
uv sync --locked --python 3.12
if ($LASTEXITCODE -ne 0) { throw 'uv sync failed' }
uv run --locked alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed' }
$api = Start-Process -FilePath "$PWD\.venv\Scripts\python.exe" -ArgumentList @('-m','uvicorn','autoprice.api.main:app_factory','--factory','--port','8000') -WindowStyle Hidden -PassThru
try {
    Write-Host 'Open http://localhost:5000. Press Ctrl+C to stop.'
    uv run --locked flask --app autoprice.web.main:create_app run --port 5000
}
finally {
    if (!$api.HasExited) { Stop-Process -Id $api.Id }
}
