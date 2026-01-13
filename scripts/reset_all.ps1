param(
    [Parameter(Mandatory = $false)]
    [string]$EnvPath,

    [Parameter(Mandatory = $false)]
    [string]$ConfirmText,

    [Parameter(Mandatory = $false)]
    [switch]$DryRun,

    [Parameter(Mandatory = $false)]
    [switch]$IncludeS3,

    [Parameter(Mandatory = $false)]
    [switch]$IncludeDatabricks,

    [Parameter(Mandatory = $false)]
    [string]$S3Bucket,

    [Parameter(Mandatory = $false)]
    [string[]]$S3Prefixes = @(
        "raw/users/",
        "raw/posts/",
        "raw/comments/",
        "raw/engagement_events/"
    ),

    [Parameter(Mandatory = $false)]
    [string]$DatabricksCatalog = "algblogs_catalog",

    [Parameter(Mandatory = $false)]
    [string[]]$DatabricksTables = @(
        "curated.topic_trends_daily",
        "curated.topic_emotion_daily",
        "curated.community_health_daily",
        "curated.moderation_flags",
        "enriched.posts_enriched",
        "curated.feed_candidates_daily"
    ),

    [Parameter(Mandatory = $false)]
    [string]$DatabricksWarehouseId
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $PSBoundParameters.ContainsKey("EnvPath") -or [string]::IsNullOrWhiteSpace($EnvPath)) {
    $EnvPath = Join-Path $RepoRoot ".env"
}

function Write-Section([string]$msg) {
    Write-Host ""
    Write-Host $msg
}

function Require-Confirm() {
    if ($ConfirmText -ne "DELETE-ALL") {
        throw "Refusing to delete. Re-run with -ConfirmText DELETE-ALL"
    }
}

function Do([string]$what, [scriptblock]$action) {
    if ($DryRun) {
        Write-Host "[dry-run] $what"
        return
    }
    Write-Host $what
    & $action
}

Require-Confirm

# Load env vars if present (for ALGBLOGS_DB_PATH, AWS_PROFILE, etc.)
if (Test-Path -LiteralPath $EnvPath) {
    try {
        & (Join-Path $RepoRoot "scripts\load_env.ps1") -Path $EnvPath -Quiet
        Write-Host "Loaded env from: $EnvPath"
    } catch {
        Write-Warning "Could not load env from $EnvPath: $($_.Exception.Message)"
    }
}

# Stop local stack (best-effort)
$stopScript = Join-Path $RepoRoot "stop_all.ps1"
if (Test-Path -LiteralPath $stopScript) {
    try {
        Do "Stopping local services (stop_all.ps1)..." { & $stopScript -Force }
    } catch {
        Write-Warning "stop_all.ps1 failed (continuing): $($_.Exception.Message)"
    }
}

Write-Section "=== Local cleanup ==="

# Remove SQLite auth DB
$defaultDb = Join-Path $RepoRoot "api\algblogs.db"
$dbPath = $env:ALGBLOGS_DB_PATH
if ([string]::IsNullOrWhiteSpace($dbPath)) { $dbPath = $defaultDb }

if (Test-Path -LiteralPath $dbPath) {
    Do "Deleting SQLite DB: $dbPath" { Remove-Item -LiteralPath $dbPath -Force }
} else {
    Write-Host "SQLite DB not found: $dbPath"
}

# Remove logs
$logsDir = Join-Path $RepoRoot "logs"
if (Test-Path -LiteralPath $logsDir) {
    Do "Deleting logs: $logsDir" { Remove-Item -LiteralPath $logsDir -Recurse -Force }
}

# Remove generated local seed data (keep folder)
$localSeedRaw = Join-Path $RepoRoot "local_seed\raw"
if (Test-Path -LiteralPath $localSeedRaw) {
    Do "Deleting local seed raw data: $localSeedRaw" { Get-ChildItem -LiteralPath $localSeedRaw -Force | Remove-Item -Recurse -Force }
}

Write-Section "=== Optional: S3 cleanup ==="
if ($IncludeS3) {
    if ([string]::IsNullOrWhiteSpace($S3Bucket)) {
        $S3Bucket = $env:ALGBLOGS_S3_BUCKET
    }
    if ([string]::IsNullOrWhiteSpace($S3Bucket)) {
        $S3Bucket = "algblogs-lakehouse-prod"
    }

    $aws = Get-Command aws -ErrorAction SilentlyContinue
    if (-not $aws) {
        throw "AWS CLI not found. Install it, or run without -IncludeS3."
    }

    foreach ($prefix in $S3Prefixes) {
        $p = $prefix
        if (-not $p.EndsWith("/")) { $p = $p + "/" }
        $uri = "s3://$S3Bucket/$p"
        Do "Deleting S3 prefix: $uri" { aws s3 rm $uri --recursive }
    }
} else {
    Write-Host "Skipping S3 (pass -IncludeS3 to enable)."
}

Write-Section "=== Optional: Databricks cleanup ==="
if ($IncludeDatabricks) {
    $dbx = Get-Command databricks -ErrorAction SilentlyContinue
    if (-not $dbx) {
        throw "Databricks CLI not found. Install it, or run without -IncludeDatabricks."
    }
    if ([string]::IsNullOrWhiteSpace($DatabricksWarehouseId)) {
        $DatabricksWarehouseId = $env:DATABRICKS_WAREHOUSE_ID
    }
    if ([string]::IsNullOrWhiteSpace($DatabricksWarehouseId)) {
        throw "Missing Databricks warehouse id. Pass -DatabricksWarehouseId or set DATABRICKS_WAREHOUSE_ID."
    }

    foreach ($t in $DatabricksTables) {
        $full = "$DatabricksCatalog.$t"
        $sql = "DROP TABLE IF EXISTS $full"
        Do "Dropping Databricks table: $full" { databricks sql statements execute --warehouse-id $DatabricksWarehouseId --statement $sql | Out-Null }
    }
} else {
    Write-Host "Skipping Databricks (pass -IncludeDatabricks to enable)."
}

Write-Section "Done."
Write-Host "If you run the local stack again, it will start from a clean state."
