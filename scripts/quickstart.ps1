# Travel Partner: set up, start and open the app on Windows (PowerShell 5.1+).
# Run it with start.bat (double-click, or type .\start.bat in a terminal).
# Native commands report failure through $LASTEXITCODE, so errors are checked by hand.
$ErrorActionPreference = 'Continue'
Set-Location (Split-Path -Parent $PSScriptRoot)

function Info([string]$Message) { Write-Host "`n[Travel Partner] $Message" -ForegroundColor Cyan }
function Fail([string]$Message) { Write-Host "`nERROR: $Message" -ForegroundColor Red; exit 1 }
function Test-Docker { docker info *> $null; return ($LASTEXITCODE -eq 0) }
function New-Secret([int]$Bytes) {
    $buffer = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buffer)
    return -join ($buffer | ForEach-Object { $_.ToString('x2') })
}
function Test-PortFree([int]$Port) {
    try {
        $listener = New-Object System.Net.Sockets.TcpListener ([System.Net.IPAddress]::Loopback), $Port
        $listener.Start(); $listener.Stop(); return $true
    } catch { return $false }
}
function Get-EnvValue([string]$Text, [string]$Key) {
    $match = [regex]::Match($Text, "(?m)^$([regex]::Escape($Key))=([^\r\n]*)")
    if ($match.Success) { return $match.Groups[1].Value } else { return $null }
}
function Set-EnvValue([string]$Text, [string]$Key, [string]$Value) {
    $pattern = "(?m)^$([regex]::Escape($Key))=[^\r\n]*"
    if ([regex]::IsMatch($Text, $pattern)) { return [regex]::Replace($Text, $pattern, { param($m) "$Key=$Value" }.GetNewClosure()) }
    return $Text.TrimEnd() + "`n$Key=$Value`n"
}
function Get-OwnPort([string]$Service, [int]$Port) {
    $published = docker compose port $Service $Port 2> $null | Select-Object -First 1
    if ($published -match ':(\d+)$') { return $Matches[1] } else { return '' }
}

Write-Host 'Travel Partner setup' -ForegroundColor Green

# 1. Docker Desktop must be installed and running.
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Fail 'Docker Desktop is not installed. Install it from https://www.docker.com/products/docker-desktop/ , start it once, then run start.bat again.'
}
if (-not (Test-Docker)) {
    $dockerDesktop = Join-Path $Env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (Test-Path $dockerDesktop) {
        Info 'Starting Docker Desktop (this can take a minute)...'
        Start-Process $dockerDesktop
    }
    for ($i = 0; $i -lt 60 -and -not (Test-Docker); $i++) { Start-Sleep -Seconds 3 }
    if (-not (Test-Docker)) { Fail 'Docker is not running. Open Docker Desktop, wait for "Engine running", then run start.bat again.' }
}
docker compose version *> $null
if ($LASTEXITCODE -ne 0) { Fail 'Docker Compose v2 is missing. Update Docker Desktop and try again.' }

# 2. Local settings: .env is created once and never uploaded to GitHub.
$envPath = Join-Path (Get-Location) '.env'
$freshEnv = $false
if (-not (Test-Path $envPath)) { Copy-Item '.env.example' $envPath; $freshEnv = $true }
$content = [System.IO.File]::ReadAllText($envPath)

# MySQL applies passwords only when its data volume is first created, so the
# example passwords are replaced only for a brand-new .env with no database yet.
$rotate = $false
if ($freshEnv) {
    $project = ''
    $nameLine = docker compose config 2> $null | Select-String '^name: (.+)$' | Select-Object -First 1
    if ($nameLine) { $project = $nameLine.Matches[0].Groups[1].Value.Trim() }
    if ($project) {
        docker volume inspect "${project}_travel_partner_mysql_data" *> $null
        $rotate = ($LASTEXITCODE -ne 0)
    }
}
$placeholders = @('local_root_change_me', 'local_app_change_me')
$secrets = [ordered]@{
    MYSQL_ROOT_PASSWORD = New-Secret 24
    MYSQL_APP_PASSWORD  = New-Secret 24
    FLASK_SECRET_KEY    = New-Secret 32
}
foreach ($key in @($secrets.Keys)) {
    $existing = Get-EnvValue $content $key
    $keep = $existing -and -not ($rotate -and ($placeholders -contains $existing))
    if (-not $keep) { $content = Set-EnvValue $content $key $secrets[$key] }
}

Write-Host 'Your Geoapify key stays in the local .env file and is never uploaded to GitHub.'
$geoapifyKey = Get-EnvValue $content 'GEOAPIFY_API_KEY'
if (-not $geoapifyKey) {
    $secure = Read-Host 'Geoapify key (press Enter to skip and add it later)' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $geoapifyKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    $content = Set-EnvValue $content 'GEOAPIFY_API_KEY' $geoapifyKey
}

# Keep each port when it is free or already used by this app; otherwise pick a free one.
$ports = @(
    @{ Key = 'APP_PORT_PUBLISHED';   Start = 5000; End = 5099; Own = (Get-OwnPort 'web' 5000) },
    @{ Key = 'MYSQL_PORT_PUBLISHED'; Start = 3306; End = 3399; Own = (Get-OwnPort 'db' 3306) }
)
foreach ($port in $ports) {
    $configured = Get-EnvValue $content $port.Key
    if ($configured -match '^\d+$' -and ($configured -eq $port.Own -or (Test-PortFree ([int]$configured)))) { continue }
    $chosen = $null
    for ($p = $port.Start; $p -le $port.End; $p++) { if (Test-PortFree $p) { $chosen = $p; break } }
    if (-not $chosen) { Fail "No free port between $($port.Start) and $($port.End). Set $($port.Key) in .env by hand." }
    if ($configured) { Write-Host "Port $configured is busy on this computer; using $chosen instead." }
    $content = Set-EnvValue $content $port.Key "$chosen"
}
[System.IO.File]::WriteAllText($envPath, $content, (New-Object System.Text.UTF8Encoding $false))
$appPort = Get-EnvValue $content 'APP_PORT_PUBLISHED'
if (-not $geoapifyKey) { Write-Host 'WARNING: no Geoapify key yet. Maps and route matching need one (add GEOAPIFY_API_KEY to .env).' -ForegroundColor Yellow }

# 3. Build and start everything.
Info 'Building and starting the app (the first run downloads a few hundred MB)...'
docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
    docker compose logs --tail=80 web db
    Fail 'Docker Compose could not start the app. See the logs above.'
}

Write-Host -NoNewline 'Waiting for the app and database'
$healthy = $false
for ($i = 0; $i -lt 90 -and -not $healthy; $i++) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "http://127.0.0.1:$appPort/health/db"
        $healthy = ($response.StatusCode -eq 200)
    } catch { }
    if (-not $healthy) { Write-Host -NoNewline '.'; Start-Sleep -Seconds 2 }
}
Write-Host ''
if (-not $healthy) {
    docker compose ps
    docker compose logs --tail=100 web db
    Fail 'The app did not become healthy. Logs are above; do not delete the database volume.'
}

Info 'Applying safe, repeatable database migrations...'
docker compose exec -T db sh /migrations/apply_all.sh
if ($LASTEXITCODE -ne 0) { Fail 'A database migration failed. Your data is untouched; see the error above.' }

# 4. Open the browser.
$appUrl = "http://localhost:$appPort"
Write-Host "`nTravel Partner is running at $appUrl" -ForegroundColor Green
Write-Host 'Stop it later with: docker compose down   (your data is kept)'
Start-Process $appUrl
