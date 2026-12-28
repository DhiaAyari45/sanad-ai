<#
Déploie Sanad AI sur une VM Azure unique (Docker Compose + HTTPS automatique).
Prérequis : Azure CLI, puis `az login` (à faire soi-même).

  .\scripts\deploy-azure.ps1 -Region francecentral -DnsLabel sanad-ai-esprit

Relancer la même commande met l'application à jour : les secrets et les données de la VM sont conservés.
Arrêter la facturation du calcul : az vm deallocate -g sanad-rg -n sanad-vm
Tout supprimer :                   az group delete -n sanad-rg
#>
param(
    [Parameter(Mandatory)][string]$Region,
    [Parameter(Mandatory)][ValidatePattern('^[a-z][a-z0-9-]{1,61}[a-z0-9]$')][string]$DnsLabel,
    [string]$VmSize = 'Standard_B2as_v2',
    [string]$ResourceGroup = 'sanad-rg',
    [string]$AutoShutdownUtc = '2200'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$vm = 'sanad-vm'; $user = 'sanad'
$key = Join-Path $env:USERPROFILE '.ssh\sanad_azure'
$fqdn = "$DnsLabel.$Region.cloudapp.azure.com"

function Assert-Ok([string]$step) { if ($LASTEXITCODE -ne 0) { throw "Échec : $step" } }

$account = az account show --query name -o tsv
Assert-Ok 'aucune session Azure. Lancer az login.'
Write-Host "Abonnement : $account | Région : $Region | Taille : $VmSize | Adresse : https://$fqdn"

if (-not (Test-Path -LiteralPath $key)) {
    New-Item -ItemType Directory -Force (Split-Path $key) | Out-Null
    cmd /c "ssh-keygen -q -t ed25519 -N `"`" -f `"$key`""
    Assert-Ok 'création de la clé SSH'
}
$myIp = (Invoke-RestMethod 'https://api.ipify.org' -TimeoutSec 15).Trim()

az group create -n $ResourceGroup -l $Region -o none
Assert-Ok 'groupe de ressources'
$existing = az vm list -g $ResourceGroup --query "[?name=='$vm'].name" -o tsv
if (-not $existing) {
    az vm create -g $ResourceGroup -n $vm --image Ubuntu2404 --size $VmSize --admin-username $user `
        --ssh-key-values "$key.pub" --public-ip-sku Standard --public-ip-address-dns-name $DnsLabel `
        --os-disk-size-gb 64 --storage-sku StandardSSD_LRS --nsg-rule NONE -o none
    Assert-Ok "création de la VM (région, taille ou quota refusé : essayer une autre région autorisée)"
    # Arrêt chaque soir pour préserver le crédit étudiant.
    az vm auto-shutdown -g $ResourceGroup -n $vm --time $AutoShutdownUtc -o none
    # Service absent de certaines régions (dont spaincentral) : l'arrêt est alors manuel.
    if ($LASTEXITCODE -ne 0) { Write-Warning "Arrêt automatique indisponible dans $Region : penser à lancer az vm deallocate -g $ResourceGroup -n $vm" }
} else {
    az vm start -g $ResourceGroup -n $vm -o none
    Assert-Ok 'démarrage de la VM'
}
# HTTP/HTTPS publics ; SSH limité à l'adresse IP actuelle de ce poste.
$nsg = "${vm}NSG"
az network nsg rule create -g $ResourceGroup --nsg-name $nsg -n web --priority 100 --access Allow --protocol Tcp `
    --destination-port-ranges 80 443 -o none
Assert-Ok 'ouverture des ports web'
az network nsg rule create -g $ResourceGroup --nsg-name $nsg -n ssh --priority 110 --access Allow --protocol Tcp `
    --destination-port-ranges 22 --source-address-prefixes "$myIp/32" -o none
Assert-Ok 'règle SSH'

$ssh = @('-i', $key, '-o', 'StrictHostKeyChecking=accept-new', '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=30')
for ($i = 0; $i -lt 30; $i++) {
    ssh @ssh "$user@$fqdn" 'true'
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 5
}
Assert-Ok 'connexion SSH'

# Sources uniquement : ni secrets locaux, ni binaires, ni dépendances.
$archive = Join-Path $env:TEMP 'sanad-deploy.tar.gz'
tar -czf $archive --exclude target --exclude node_modules --exclude dist --exclude .angular --exclude __pycache__ `
    --exclude .env --exclude .env.prod -C $repo Backend Frontend
Assert-Ok 'archive'
scp @ssh $archive "${user}@${fqdn}:sanad.tar.gz"
Assert-Ok 'envoi des sources'
Remove-Item -LiteralPath $archive

$remote = @"
set -e
command -v docker >/dev/null || { sudo apt-get -o DPkg::Lock::Timeout=300 update -q; sudo DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -yq docker.io docker-compose-v2 docker-buildx; }
[ -f /swapfile ] || { sudo fallocate -l 4G /swapfile; sudo chmod 600 /swapfile; sudo mkswap /swapfile; sudo swapon /swapfile; echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab; }
mkdir -p sanad-ai
tar -xzf sanad.tar.gz -C sanad-ai
cd sanad-ai/Backend/Infrastructure
[ -f .env.prod ] || bash generate-env.sh https://$fqdn
sudo COMPOSE_PARALLEL_LIMIT=1 docker compose --env-file .env.prod -f compose.prod.yml build
sudo docker compose --env-file .env.prod -f compose.prod.yml up -d
sudo docker compose --env-file .env.prod -f compose.prod.yml ps
"@ -replace "`r", ''
$remote | ssh @ssh "$user@$fqdn" "tr -d '\015' | bash"
Assert-Ok 'installation sur la VM'

$routes = 'accreditation', 'consultation', 'records', 'resources', 'emergencies', 'notifications', 'messaging', 'ai'
$deadline = (Get-Date).AddMinutes(8)
foreach ($route in $routes) {
    do {
        $code = curl.exe -s -m 10 -o NUL -w '%{http_code}' "https://$fqdn/api/$route/status"
        if ($code -eq '200') { break }
        Start-Sleep -Seconds 5
    } while ((Get-Date) -lt $deadline)
    Write-Host "$route : $code"
    if ($code -ne '200') { throw "La route $route ne répond pas." }
}
Write-Host "Sanad AI en ligne : https://$fqdn"
Write-Host "Console Keycloak : ssh -i `"$key`" -L 8180:127.0.0.1:8180 $user@$fqdn puis http://localhost:8180/auth/admin"
