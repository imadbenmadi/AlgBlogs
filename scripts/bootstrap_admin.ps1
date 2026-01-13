param(
    [Parameter(Mandatory = $false)]
    [string]$EnvPath,

    [Parameter(Mandatory = $false)]
    [string]$Email = "admin@algblogs.local",

    [Parameter(Mandatory = $false)]
    [string]$Password,

    [Parameter(Mandatory = $false)]
    [string]$JwtSecret,

    [Parameter(Mandatory = $false)]
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $PSBoundParameters.ContainsKey("EnvPath") -or [string]::IsNullOrWhiteSpace($EnvPath)) {
    $EnvPath = Join-Path $RepoRoot ".env"
}

function New-RandomSecret([int]$bytes = 32) {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $buf = New-Object byte[] $bytes
    $rng.GetBytes($buf)
    ($buf | ForEach-Object { $_.ToString("x2") }) -join ""
}

function Upsert-EnvLine([string[]]$lines, [string]$key, [string]$value) {
    $pattern = "^\s*" + [Regex]::Escape($key) + "\s*="
    $idx = -1
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match $pattern) { $idx = $i; break }
    }
    $newLine = "$key=$value"
    if ($idx -ge 0) {
        $lines[$idx] = $newLine
        return ,$lines
    }
    return ,($lines + $newLine)
}

if (-not (Test-Path -LiteralPath $EnvPath)) {
    if (-not $Force) {
        throw "Env file not found at $EnvPath. Create it (or pass -Force to create)."
    }
    New-Item -ItemType File -Path $EnvPath -Force | Out-Null
}

if (-not $Password) {
    $Password = New-RandomSecret 18
}
if (-not $JwtSecret) {
    $JwtSecret = New-RandomSecret 48
}

$raw = Get-Content -LiteralPath $EnvPath -Encoding UTF8
$lines = @($raw)
$lines = Upsert-EnvLine $lines "ADMIN_EMAIL" $Email
$lines = Upsert-EnvLine $lines "ADMIN_PASSWORD" $Password

# If JWT_SECRET is missing, also write it (required for tokens).
$lines = Upsert-EnvLine $lines "JWT_SECRET" $JwtSecret

$lines | Set-Content -LiteralPath $EnvPath -Encoding UTF8

Write-Host "Updated: $EnvPath"
Write-Host "- ADMIN_EMAIL=$Email"
Write-Host "- ADMIN_PASSWORD=$Password"
Write-Host "- JWT_SECRET set"
Write-Host ""
Write-Host "Next: restart API (run_all.ps1 reloads .env automatically)."
Write-Host "Then login at Admin UI with the email/password above."
