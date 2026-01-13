param(
    [Parameter(Mandatory = $false)]
    [string]$EnvPath,

    [Parameter(Mandatory = $false)]
    [string]$ApiUrl = "http://localhost:8000",

    [Parameter(Mandatory = $false)]
    [int]$Users = 100,

    [Parameter(Mandatory = $false)]
    [int]$PostsPerUser = 20,

    [Parameter(Mandatory = $false)]
    [int]$CommentsPerPost = 3,

    [Parameter(Mandatory = $false)]
    [double]$EngagementMultiplier = 1.0,

    [Parameter(Mandatory = $false)]
    [switch]$ShowAnalyticsSample
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $PSBoundParameters.ContainsKey("EnvPath") -or [string]::IsNullOrWhiteSpace($EnvPath)) {
    $EnvPath = Join-Path $RepoRoot ".env"
}

# Load env (ADMIN_EMAIL/ADMIN_PASSWORD/JWT_SECRET/AWS creds)
if (Test-Path -LiteralPath $EnvPath) {
    try {
        & (Join-Path $RepoRoot "scripts\load_env.ps1") -Path $EnvPath -Quiet
        Write-Host "Loaded env from: $EnvPath"
    } catch {
        Write-Warning "Could not load env from $EnvPath: $($_.Exception.Message)"
    }
}

if ([string]::IsNullOrWhiteSpace($env:ADMIN_EMAIL) -or [string]::IsNullOrWhiteSpace($env:ADMIN_PASSWORD)) {
    throw "ADMIN_EMAIL/ADMIN_PASSWORD not set. Run scripts\\bootstrap_admin.ps1, restart the API, then re-run this script."
}

$loginBody = @{ email = $env:ADMIN_EMAIL; password = $env:ADMIN_PASSWORD } | ConvertTo-Json
$loginUrl = "$ApiUrl/admin/auth/login"

Write-Host "Logging in as admin ($($env:ADMIN_EMAIL))..."
$login = Invoke-RestMethod -Method Post -Uri $loginUrl -Body $loginBody -ContentType "application/json"
$token = $login.token
if (-not $token) { throw "Admin login failed: token missing." }

$headers = @{ Authorization = "Bearer $token" }

$seedUrl = "$ApiUrl/admin/seed"
$seedBody = @{
    users = $Users
    posts_per_user = $PostsPerUser
    comments_per_post = $CommentsPerPost
    engagement_multiplier = $EngagementMultiplier
} | ConvertTo-Json

Write-Host "Seeding demo data: users=$Users posts_per_user=$PostsPerUser comments_per_post=$CommentsPerPost engagement_multiplier=$EngagementMultiplier"
$seed = Invoke-RestMethod -Method Post -Uri $seedUrl -Headers $headers -Body $seedBody -ContentType "application/json"

Write-Host ""
Write-Host "Seed complete."
Write-Host $seed.message

if ($seed.s3_paths) {
    Write-Host ""
    Write-Host "Written objects:" 
    $seed.s3_paths | ForEach-Object { Write-Host "- $_" }
}

if ($ShowAnalyticsSample) {
    Write-Host ""
    Write-Host "Fetching analytics samples..."

    $emoUrl = "$ApiUrl/admin/analytics/emotion?limit=10"
    $chUrl = "$ApiUrl/admin/analytics/community-health?limit=10"

    try {
        $emo = Invoke-RestMethod -Method Get -Uri $emoUrl -Headers $headers
        Write-Host ""
        Write-Host "Emotion analytics (first 10 rows):"
        $emo | Select-Object -First 10 | Format-Table | Out-String | Write-Host
    } catch {
        Write-Warning "Emotion analytics fetch failed: $($_.Exception.Message)"
    }

    try {
        $ch = Invoke-RestMethod -Method Get -Uri $chUrl -Headers $headers
        Write-Host ""
        Write-Host "Community health (first 10 rows):"
        $ch | Select-Object -First 10 | Format-Table | Out-String | Write-Host
    } catch {
        Write-Warning "Community health fetch failed: $($_.Exception.Message)"
    }
}

Write-Host ""
Write-Host "Next: open Users UI feed (http://localhost:3000) and Admin analytics (http://localhost:3001/emotion, /community-health)."
