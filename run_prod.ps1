param(
    [Parameter(Mandatory = $false)]
    [string]$EnvPath,

    [Parameter(Mandatory = $false)]
    [string]$LogsDir,

    [Parameter(Mandatory = $false)]
    [switch]$NoKillExisting,

    [Parameter(Mandatory = $false)]
    [switch]$SkipBuild,

    [Parameter(Mandatory = $false)]
    [switch]$SkipApi,

    [Parameter(Mandatory = $false)]
    [switch]$SkipUsersUi,

    [Parameter(Mandatory = $false)]
    [switch]$SkipAdminDashboard,

    [Parameter(Mandatory = $false)]
    [int]$ApiWorkers = 2
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $PSBoundParameters.ContainsKey("EnvPath") -or [string]::IsNullOrWhiteSpace($EnvPath)) {
    $EnvPath = Join-Path $RepoRoot ".env"
}
if (-not $PSBoundParameters.ContainsKey("LogsDir") -or [string]::IsNullOrWhiteSpace($LogsDir)) {
    $LogsDir = Join-Path $RepoRoot "logs"
}

Write-Host "=== AlgBlogs production runner ==="
Write-Host "Delegating to run_all.ps1 -Production (single source of truth)."
Write-Host ""

$runAll = Join-Path $RepoRoot "run_all.ps1"
if (-not (Test-Path -LiteralPath $runAll)) {
    throw "Missing run_all.ps1 at $runAll"
}

$params = @{
    Production = $true
    EnvPath = $EnvPath
    LogsDir = $LogsDir
    NoKillExisting = $NoKillExisting
    SkipBuild = $SkipBuild
    SkipApi = $SkipApi
    SkipUsersUi = $SkipUsersUi
    SkipAdminDashboard = $SkipAdminDashboard
    ApiWorkers = $ApiWorkers
}

& $runAll @params
