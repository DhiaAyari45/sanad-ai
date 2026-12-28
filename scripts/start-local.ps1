param([switch]$Rebuild)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$logs = Join-Path $repo 'output\runtime'
New-Item -ItemType Directory -Path $logs -Force | Out-Null

function Test-LocalPort([int]$port) {
    # Angular (Vite) peut n'écouter que sur ::1 : tester IPv4 puis IPv6.
    foreach ($address in @('127.0.0.1', '::1')) {
        $ip = [System.Net.IPAddress]::Parse($address)
        $socket = [System.Net.Sockets.TcpClient]::new($ip.AddressFamily)
        try {
            $pending = $socket.ConnectAsync($ip, $port)
            if ($pending.Wait(500) -and $socket.Connected) { return $true }
        } catch { }
        finally { $socket.Dispose() }
    }
    return $false
}

function Wait-LocalPort([int]$port, [int]$seconds = 90) {
    for ($attempt = 0; $attempt -lt $seconds; $attempt++) {
        if (Test-LocalPort $port) { return }
        Start-Sleep -Seconds 1
    }
    throw "Le port $port n'a pas démarré. Consulter output/runtime/."
}

function Get-HttpStatus([string]$url) {
    try { return [int](Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5).StatusCode }
    catch {
        if ($_.Exception.Response) { return [int]$_.Exception.Response.StatusCode }
        return 0
    }
}

# Un port ouvert ne suffit pas (Docker l'ouvre avant que l'application réponde) : attendre un HTTP 200.
function Wait-HttpOk([string]$url, [int]$seconds = 120) {
    $clock = [Diagnostics.Stopwatch]::StartNew()
    do {
        $status = Get-HttpStatus $url
        if ($status -eq 200) { return }
        Start-Sleep -Milliseconds 500
    } while ($clock.Elapsed.TotalSeconds -lt $seconds)
    throw "$url ne répond pas (dernier statut : $status). Consulter output/runtime/."
}

$startup = [Diagnostics.Stopwatch]::StartNew()
# Réglages de développement : compilation JIT légère et mémoire bornée pour lancer dix JVM sur un même poste.
$jvmOptions = @('-XX:TieredStopAtLevel=1', '-XX:+UseSerialGC', '-Xms64m', '-Xmx384m')

# Secrets locaux : Backend/Infrastructure/.env (ignoré par Git), créé depuis .env.example au premier lancement.
$infra = Join-Path $repo 'Backend\Infrastructure'
$envFile = Join-Path $infra '.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $secret = [Convert]::ToBase64String($bytes) -replace '[+/=]', ''
    $template = [IO.File]::ReadAllText((Join-Path $infra '.env.example'))
    [IO.File]::WriteAllText($envFile, ($template -replace '(?m)^SANAD_INTERNAL_CLIENT_SECRET=.*$', "SANAD_INTERNAL_CLIENT_SECRET=$secret"))
    Write-Host 'Fichier Backend/Infrastructure/.env créé avec un secret de service aléatoire.'
}
$secrets = @{}
foreach ($line in [IO.File]::ReadAllLines($envFile)) {
    if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)$') { $secrets[$Matches[1]] = $Matches[2].Trim() }
}
# Valeurs communes héritées par chaque processus lancé.
foreach ($key in 'RABBITMQ_PASSWORD', 'MINIO_ROOT_USER', 'MINIO_ROOT_PASSWORD', 'DOCUMENT_ENCRYPTION_SECRET', 'SANAD_INTERNAL_CLIENT_SECRET') {
    if ($secrets.ContainsKey($key)) { Set-Item "env:$key" $secrets[$key] }
}

function Start-JavaService([string]$folder, [string]$name, [int]$port, [string]$dbSecret = '') {
    if (Test-LocalPort $port) { Write-Host "$name déjà actif sur $port"; return }
    # Mot de passe de la base propre au service (variable DB_PASSWORD lue par Spring).
    if ($dbSecret -and $secrets.ContainsKey($dbSecret)) { $env:DB_PASSWORD = $secrets[$dbSecret] } else { Remove-Item env:DB_PASSWORD -ErrorAction SilentlyContinue }
    $dir = Join-Path $repo "Backend\$folder"
    $jar = Join-Path $dir "target\$name-0.0.1-SNAPSHOT.jar"
    if ($Rebuild -or -not (Test-Path -LiteralPath $jar)) {
        Push-Location $dir
        try {
            & .\mvnw.cmd package -q -DskipTests
            if ($LASTEXITCODE -ne 0) { throw "Compilation échouée : $name" }
        } finally { Pop-Location }
    }
    # Écoute uniquement sur la machine locale : seuls le Gateway et les services entre eux y accèdent.
    Start-Process -FilePath 'java' -ArgumentList ($jvmOptions + @('-Dserver.address=127.0.0.1', '-jar', ('"' + $jar + '"'))) -WorkingDirectory $dir `
        -RedirectStandardOutput (Join-Path $logs "$name.out.log") `
        -RedirectStandardError (Join-Path $logs "$name.err.log") -WindowStyle Hidden | Out-Null
    Write-Host "Démarrage de $name sur $port"
}

& docker compose --env-file $envFile -f (Join-Path $infra 'compose.dev.yml') up -d
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose a échoué.' }
# Config et Eureka ne dépendent pas de Docker : les démarrer pendant que Keycloak et les bases s'initialisent.
Start-JavaService 'equipe\config-service' 'config-service' 8888
Start-JavaService 'equipe\discovery-service' 'discovery-service' 8761
& docker compose --env-file $envFile -f (Join-Path $infra 'compose.dev.yml') up -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'Les bases ou RabbitMQ ne sont pas prêts.' }
Wait-HttpOk 'http://127.0.0.1:8180/realms/sanad/.well-known/openid-configuration' 180
Wait-HttpOk 'http://127.0.0.1:8888/actuator/health'
Wait-HttpOk 'http://127.0.0.1:8761/actuator/health'

$services = @(
    @('mohamed-amine-jery\accreditation-service', 'accreditation-service', 8081, 'ACCREDITATION_DB_PASSWORD'),
    @('rayen-haddad\consultation-service', 'consultation-service', 8082, 'CONSULTATION_DB_PASSWORD'),
    @('chahine-tabbabi\medical-record-service', 'medical-record-service', 8083, ''),
    @('dhia-ayari\resources-service', 'resources-service', 8084, 'RESOURCES_DB_PASSWORD'),
    @('firas-khatib\emergency-service', 'emergency-service', 8085, ''),
    @('equipe\notification-service', 'notification-service', 8086, ''),
    @('aziz-rajhi\messaging-service', 'messaging-service', 8087, 'MESSAGING_DB_PASSWORD'),
    @('equipe\gateway-service', 'gateway-service', 8080, '')
)
foreach ($service in $services) { Start-JavaService $service[0] $service[1] $service[2] $service[3] }
Remove-Item env:DB_PASSWORD -ErrorAction SilentlyContinue

if (-not (Test-LocalPort 8000)) {
    $dir = Join-Path $repo 'Backend\aziz-rajhi\ai-service'
    # 127.0.0.1 plutôt que localhost : sous Windows, Python essaie d'abord ::1 et perd ~2 s par connexion.
    $env:AI_DATABASE_URL = "postgresql://sanad_ai:$($secrets['AI_DB_PASSWORD'])@127.0.0.1:5436/sanad_ai"
    $env:RABBITMQ_HOST = '127.0.0.1'
    Start-Process -FilePath 'python' -ArgumentList 'run.py' -WorkingDirectory $dir `
        -RedirectStandardOutput (Join-Path $logs 'ai-service.out.log') `
        -RedirectStandardError (Join-Path $logs 'ai-service.err.log') -WindowStyle Hidden | Out-Null
}
if (-not (Test-LocalPort 4200)) {
    $dir = Join-Path $repo 'Frontend\sanad-web'
    if (-not (Test-Path -LiteralPath (Join-Path $dir 'node_modules'))) {
        Push-Location $dir
        try {
            & npm.cmd install
            if ($LASTEXITCODE -ne 0) { throw 'Installation npm échouée.' }
        } finally { Pop-Location }
    }
    Start-Process -FilePath 'npm.cmd' -ArgumentList 'start' -WorkingDirectory $dir `
        -RedirectStandardOutput (Join-Path $logs 'angular.out.log') `
        -RedirectStandardError (Join-Path $logs 'angular.err.log') -WindowStyle Hidden | Out-Null
}

foreach ($port in @(8080, 8081, 8082, 8083, 8084, 8085, 8086, 8087, 8000, 4200)) {
    Wait-LocalPort $port 120
}
# Vérifier chaque route à travers le Gateway : prêt signifie que le Gateway a découvert tous les services.
foreach ($route in @('accreditation', 'consultation', 'records', 'resources', 'emergencies', 'notifications', 'messaging', 'ai')) {
    Wait-HttpOk "http://127.0.0.1:8080/api/$route/status" 60
}
Write-Host "Sanad AI prêt en $([int]$startup.Elapsed.TotalSeconds) s : http://localhost:4200/"
