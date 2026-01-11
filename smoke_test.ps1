param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$UsersBase = "http://127.0.0.1:3000",
    [string]$AdminBase = "http://127.0.0.1:3001",
    [string]$AdminEmail = "admin@algblogs.local",
    [string]$AdminPassword = "admin1234",
    [int]$TimeoutSeconds = 60
)

$ErrorActionPreference = "Stop"

function Assert-True([bool]$Condition, [string]$Message) {
    if (-not $Condition) {
        throw "ASSERT_FAILED: $Message"
    }
}

function Wait-ForHealth([string]$BaseUrl, [int]$MaxSeconds) {
    $deadline = (Get-Date).AddSeconds($MaxSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/health" -TimeoutSec 5
            if ($resp.StatusCode -eq 200) {
                return $true
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

Write-Host "== AlgBlogs Smoke Test =="
Write-Host "API:   $ApiBase"
Write-Host "Users: $UsersBase"
Write-Host "Admin: $AdminBase"
Write-Host ""

Write-Host "[1/6] Waiting for API /health..."
Assert-True (Wait-ForHealth -BaseUrl $ApiBase -MaxSeconds $TimeoutSeconds) "API did not become healthy within ${TimeoutSeconds}s"

Write-Host "[2/6] Basic API endpoints..."
$health = Invoke-RestMethod -Uri "$ApiBase/health" -TimeoutSec 10
Assert-True ($health.status -eq "healthy") "/health did not return status=healthy"

Write-Host "[3/6] Admin auth + protected endpoints..."
# Protected endpoint should reject without token
$protectedRejected = $false
try {
    Invoke-WebRequest -UseBasicParsing -Uri "$ApiBase/admin/stats" -TimeoutSec 10 | Out-Null
} catch {
    $code = $_.Exception.Response.StatusCode.value__
    if ($code -in 401,403) { $protectedRejected = $true }
}
Assert-True $protectedRejected "Expected /admin/stats to reject without auth (401/403)"

$adminLogin = Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/auth/login" -ContentType 'application/json' -Body (ConvertTo-Json @{ email=$AdminEmail; password=$AdminPassword })
Assert-True ($adminLogin.token -like '*.*.*') "Admin login did not return a JWT"
$adminHeaders = @{ Authorization = "Bearer $($adminLogin.token)" }

$stats = Invoke-RestMethod -Uri "$ApiBase/admin/stats" -Headers $adminHeaders
Assert-True ($stats.users_count -ge 0) "Admin stats missing users_count"

$analysis = Invoke-RestMethod -Uri "$ApiBase/admin/auth/analysis" -Headers $adminHeaders
Assert-True ($analysis.total_attempts -ge 1) "Admin analysis missing/invalid total_attempts"

$history = Invoke-RestMethod -Uri "$ApiBase/admin/auth/login-history?limit=3" -Headers $adminHeaders
Assert-True ($history.Count -ge 1) "Admin login history empty"

Write-Host "[4/6] Admin events + pipelines + seed..."
$now = [DateTime]::UtcNow
$start = $now.AddHours(1).ToString('s')
$end = $now.AddHours(2).ToString('s')
$event = Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/events" -Headers $adminHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ event_type='football'; title='Smoke Event'; start_time=$start; end_time=$end; wilaya_id=16; keywords=@('algeria','match'); priority=3 })
Assert-True ([string]::IsNullOrWhiteSpace($event.event_id) -eq $false) "Event create did not return event_id"
$events = Invoke-RestMethod -Uri "$ApiBase/admin/events" -Headers $adminHeaders
Assert-True ($events.Count -ge 1) "Events list empty after creating event"
$del = Invoke-RestMethod -Method Delete -Uri "$ApiBase/admin/events/$($event.event_id)" -Headers $adminHeaders
Assert-True ($del.success -eq $true) "Event delete did not return success=true"

$runs = Invoke-RestMethod -Uri "$ApiBase/admin/pipelines/runs?limit=2" -Headers $adminHeaders
Assert-True ($runs.runs.Count -ge 1) "Pipelines runs list empty"
$trigger = Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/pipelines/trigger" -Headers $adminHeaders -ContentType 'application/json' -Body '{"pipeline_name":"raw_to_staged","params":{}}'
Assert-True ($trigger.success -eq $true) "Pipelines trigger did not return success=true"

$seed = Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/seed" -Headers $adminHeaders -ContentType 'application/json' -Body '{"users":2,"posts_per_user":1,"comments_per_post":1,"engagement_multiplier":1}'
Assert-True ($seed.s3_paths.Count -ge 1) "Seed did not return any output paths"
$firstPath = $seed.s3_paths[0]
if ($firstPath -and -not ($firstPath -like 's3://*')) {
    Assert-True (Test-Path $firstPath) "Seed output path does not exist on disk: $firstPath"
}

Write-Host "[5/6] User auth (email + phone)..."
$rand = Get-Random
$email = "u$rand@example.com"
$reg = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/register" -ContentType 'application/json' -Body (ConvertTo-Json @{ email=$email; username="u$rand"; password='passw0rd!'; wilaya_id=16 })
Assert-True ($reg.token -like '*.*.*') "User register (email) did not return JWT"
$uHeaders = @{ Authorization = "Bearer $($reg.token)" }
$me = Invoke-RestMethod -Uri "$ApiBase/auth/me" -Headers $uHeaders
Assert-True ($me.email -eq $email) "/auth/me did not return expected email"

$login = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/login" -ContentType 'application/json' -Body (ConvertTo-Json @{ email=$email; password='passw0rd!' })
Assert-True ($login.token -like '*.*.*') "User login (email) did not return JWT"

$phone = "+213555" + (Get-Random -Minimum 100000 -Maximum 999999)
$reg2 = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/register" -ContentType 'application/json' -Body (ConvertTo-Json @{ phone=$phone; username="p$rand"; password='passw0rd!'; wilaya_id=16 })
Assert-True ($reg2.token -like '*.*.*') "User register (phone) did not return JWT"
$login2 = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/login" -ContentType 'application/json' -Body (ConvertTo-Json @{ phone=$phone; password='passw0rd!' })
Assert-True ($login2.token -like '*.*.*') "User login (phone) did not return JWT"

Write-Host "[6/6] Public endpoints + UI routes..."
$feed = Invoke-RestMethod -Uri "$ApiBase/feed?page=1&page_size=2"
Assert-True ($feed.items.Count -ge 1) "Feed returned no items"
$trends = Invoke-RestMethod -Uri "$ApiBase/trends?limit=3"
Assert-True ($trends.Count -ge 1) "Trends returned empty"

$uLogin = Invoke-WebRequest -UseBasicParsing -Uri "$UsersBase/login" -TimeoutSec 10
Assert-True ($uLogin.StatusCode -eq 200) "Users UI /login not 200"
$uRegister = Invoke-WebRequest -UseBasicParsing -Uri "$UsersBase/register" -TimeoutSec 10
Assert-True ($uRegister.StatusCode -eq 200) "Users UI /register not 200"
$aLogin = Invoke-WebRequest -UseBasicParsing -Uri "$AdminBase/login" -TimeoutSec 10
Assert-True ($aLogin.StatusCode -eq 200) "Admin UI /login not 200"
$aReports = Invoke-WebRequest -UseBasicParsing -Uri "$AdminBase/reports" -TimeoutSec 10
Assert-True ($aReports.StatusCode -eq 200) "Admin UI /reports not 200"

Write-Host ""
Write-Host "SMOKE_TEST_OK"
