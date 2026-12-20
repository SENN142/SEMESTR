# Generate local configuration for Docker without overwriting an existing .env.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (Test-Path .env) { Write-Host '.env already exists. Left untouched.'; exit }
function New-RandomHex([int]$count) {
    $bytes = New-Object byte[] $count
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}
$password = New-RandomHex 24
$secret = New-RandomHex 32
@"
SECRET_KEY=$secret
DATABASE_URL=postgresql+psycopg://autoprice:$password@db:5432/autoprice
POSTGRES_USER=autoprice
POSTGRES_PASSWORD=$password
POSTGRES_DB=autoprice
ML_API_URL=http://fastapi:8000
MODEL_DIR=artifacts
COOKIE_SECURE=0
"@ | Set-Content -Encoding ascii .env
Write-Host '.env generated. Run docker compose up --build.'
