param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$UsersBase = "http://127.0.0.1:3000",
    [string]$AdminBase = "http://127.0.0.1:3001",
    [string]$AdminEmail = "admin@admin.com",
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

function Wait-ForUrl([string]$Url, [int]$MaxSeconds) {
    $deadline = (Get-Date).AddSeconds($MaxSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 5
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 500) {
                return $true
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

function Get-Url([string]$Url, [int]$TimeoutSec = 60) {
    # Next.js dev can compile on first request; allow a retry.
    try {
        return Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec $TimeoutSec
    } catch {
        Start-Sleep -Seconds 2
        return Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec $TimeoutSec
    }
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

$pipelines = Invoke-RestMethod -Uri "$ApiBase/admin/pipelines" -Headers $adminHeaders
Assert-True ($pipelines.pipelines.Count -ge 1) "Pipelines list empty"
$pipelineId = $pipelines.pipelines[0].pipeline_id
Assert-True ([string]::IsNullOrWhiteSpace($pipelineId) -eq $false) "First pipeline_id missing"

$trigger = Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/pipelines/trigger" -Headers $adminHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ pipeline_name=$pipelineId; params=@{} })
Assert-True ($trigger.success -eq $true) "Pipelines trigger did not return success=true"
$triggerRunId = $trigger.run_id

# Wait for the triggered run to appear (Airflow can be slightly async)
$deadline = (Get-Date).AddSeconds(45)
$runId = $null
while ((Get-Date) -lt $deadline) {
    $runsForPipeline = Invoke-RestMethod -Uri "$ApiBase/admin/pipelines/$pipelineId/runs?limit=10" -Headers $adminHeaders
    if ($runsForPipeline.runs -and $runsForPipeline.runs.Count -gt 0) {
        $runId = $runsForPipeline.runs[0].run_id
        if ($triggerRunId) {
            $match = $runsForPipeline.runs | Where-Object { $_.run_id -eq $triggerRunId } | Select-Object -First 1
            if ($match) { $runId = $match.run_id }
        }
        break
    }
    Start-Sleep -Seconds 2
}
Assert-True (-not [string]::IsNullOrWhiteSpace($runId)) "Pipeline runs did not appear in time"

$detail = Invoke-RestMethod -Uri "$ApiBase/admin/pipelines/$pipelineId/runs/$runId" -Headers $adminHeaders
Assert-True ($detail.tasks.Count -ge 1) "Pipeline run detail returned no tasks"
$task = ($detail.tasks | Where-Object { $_.task_id -and ($_.try_number -as [int]) -ge 1 } | Select-Object -First 1)
if (-not $task) { $task = $detail.tasks[0] }
$taskId = $task.task_id
Assert-True (-not [string]::IsNullOrWhiteSpace($taskId)) "Pipeline task_id missing"

$tryNum = 1
if ($task.try_number) {
    try { $tryNum = [int]$task.try_number } catch { $tryNum = 1 }
}

$logs = $null
$deadline = (Get-Date).AddSeconds(30)
while ((Get-Date) -lt $deadline) {
    $logs = Invoke-RestMethod -Uri "$ApiBase/admin/pipelines/$pipelineId/runs/$runId/tasks/$taskId/logs?try_number=$tryNum" -Headers $adminHeaders
    if ($logs -and ($logs.content -as [string]) -and -not [string]::IsNullOrWhiteSpace($logs.content)) {
        break
    }
    Start-Sleep -Seconds 2
}
if (-not $logs) {
    throw "ASSERT_FAILED: Pipeline task logs request failed"
}
if ([string]::IsNullOrWhiteSpace($logs.content)) {
    Write-Host "WARN: Pipeline task logs are empty (this can be normal for quick/no-op tasks)"
}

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

Write-Host "[5.5/6] User post + comment + engagement + profile..."
$post = Invoke-RestMethod -Method Post -Uri "$ApiBase/posts" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ title='Smoke Post'; body='Hello from smoke test'; topic_id='general'; language='en' })
Assert-True (-not [string]::IsNullOrWhiteSpace($post.post_id)) "Create post did not return post_id"
$postId = $post.post_id

$comment = Invoke-RestMethod -Method Post -Uri "$ApiBase/posts/$postId/comments" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ body='Smoke comment' })
Assert-True (-not [string]::IsNullOrWhiteSpace($comment.comment_id)) "Add comment did not return comment_id"

$comments = Invoke-RestMethod -Uri "$ApiBase/posts/$postId/comments" -Headers $uHeaders
Assert-True ($comments.Count -ge 1) "Comments list empty after adding comment"

# Engagement (best-effort checks; ensure no 401 and that metrics reflect at least upvote+comments)
Invoke-RestMethod -Method Post -Uri "$ApiBase/engagement/view" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ post_id=$postId }) | Out-Null
Invoke-RestMethod -Method Post -Uri "$ApiBase/engagement/upvote" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ post_id=$postId }) | Out-Null
Invoke-RestMethod -Method Post -Uri "$ApiBase/engagement/downvote" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ post_id=$postId }) | Out-Null
Invoke-RestMethod -Method Post -Uri "$ApiBase/engagement/report" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ post_id=$postId; reason='Smoke report' }) | Out-Null

$p = Invoke-RestMethod -Uri "$ApiBase/posts/$postId" -Headers $uHeaders
Assert-True ($p.metrics.comments -ge 1) "Post metrics.comments did not reflect comment"
Assert-True ($p.metrics.upvotes -ge 1) "Post metrics.upvotes did not reflect upvote"

$newUsername = "u${rand}_edit"
$updatedMe = Invoke-RestMethod -Method Patch -Uri "$ApiBase/users/me" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ username=$newUsername })
Assert-True ($updatedMe.username -eq $newUsername) "PATCH /users/me did not update username"

$pw = "passw0rd!"
$pw2 = "passw0rd!!"
$pwRes = Invoke-RestMethod -Method Post -Uri "$ApiBase/users/me/change-password" -Headers $uHeaders -ContentType 'application/json' -Body (ConvertTo-Json @{ current_password=$pw; new_password=$pw2 })
Assert-True ($pwRes.success -eq $true) "Change password did not return success=true"
$loginNew = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/login" -ContentType 'application/json' -Body (ConvertTo-Json @{ email=$email; password=$pw2 })
Assert-True ($loginNew.token -like '*.*.*') "User login with new password failed"

Write-Host "[6/6] Public endpoints + UI routes..."
$feed = Invoke-RestMethod -Uri "$ApiBase/feed?page=1&page_size=2"
Assert-True ($feed.items.Count -ge 1) "Feed returned no items"
$trends = Invoke-RestMethod -Uri "$ApiBase/trends?limit=3"
Assert-True ($trends.Count -ge 1) "Trends returned empty"

if (Wait-ForUrl -Url "$UsersBase/login" -MaxSeconds $TimeoutSeconds) {
    $uiTimeout = 60
    # Warm-up (dev compile)
    [void](Get-Url -Url "$UsersBase/" -TimeoutSec $uiTimeout)

    $uHome = Get-Url -Url "$UsersBase/" -TimeoutSec $uiTimeout
    Assert-True ($uHome.StatusCode -eq 200) "Users UI / not 200"
    $uLogin = Get-Url -Url "$UsersBase/login" -TimeoutSec $uiTimeout
    Assert-True ($uLogin.StatusCode -eq 200) "Users UI /login not 200"
    $uRegister = Get-Url -Url "$UsersBase/register" -TimeoutSec $uiTimeout
    Assert-True ($uRegister.StatusCode -eq 200) "Users UI /register not 200"

    $uExplore = Get-Url -Url "$UsersBase/explore" -TimeoutSec $uiTimeout
    Assert-True ($uExplore.StatusCode -eq 200) "Users UI /explore not 200"
    $uTrending = Get-Url -Url "$UsersBase/trending" -TimeoutSec $uiTimeout
    Assert-True ($uTrending.StatusCode -eq 200) "Users UI /trending not 200"
    $uNewPost = Get-Url -Url "$UsersBase/posts/new" -TimeoutSec $uiTimeout
    Assert-True ($uNewPost.StatusCode -eq 200) "Users UI /posts/new not 200"
    $uPost = Get-Url -Url "$UsersBase/posts/$postId" -TimeoutSec $uiTimeout
    Assert-True ($uPost.StatusCode -eq 200) "Users UI /posts/{postId} not 200"
    $uProfile = Get-Url -Url "$UsersBase/profile" -TimeoutSec $uiTimeout
    Assert-True ($uProfile.StatusCode -eq 200) "Users UI /profile not 200"
    $uMyPosts = Get-Url -Url "$UsersBase/profile/posts" -TimeoutSec $uiTimeout
    Assert-True ($uMyPosts.StatusCode -eq 200) "Users UI /profile/posts not 200"
} else {
    Write-Host "SKIP: Users UI not reachable at $UsersBase"
}

if (Wait-ForUrl -Url "$AdminBase/login" -MaxSeconds $TimeoutSeconds) {
    $uiTimeout = 60
    [void](Get-Url -Url "$AdminBase/login" -TimeoutSec $uiTimeout)

    $aLogin = Get-Url -Url "$AdminBase/login" -TimeoutSec $uiTimeout
    Assert-True ($aLogin.StatusCode -eq 200) "Admin UI /login not 200"
    $aReports = Get-Url -Url "$AdminBase/reports" -TimeoutSec $uiTimeout
    Assert-True ($aReports.StatusCode -eq 200) "Admin UI /reports not 200"

    $aPipelines = Get-Url -Url "$AdminBase/pipelines" -TimeoutSec $uiTimeout
    Assert-True ($aPipelines.StatusCode -eq 200) "Admin UI /pipelines not 200"
    $aPipeline = Get-Url -Url "$AdminBase/pipelines/$pipelineId" -TimeoutSec $uiTimeout
    Assert-True ($aPipeline.StatusCode -eq 200) "Admin UI /pipelines/{pipelineId} not 200"
    $aRun = Get-Url -Url "$AdminBase/pipelines/$pipelineId/runs/$runId" -TimeoutSec $uiTimeout
    Assert-True ($aRun.StatusCode -eq 200) "Admin UI /pipelines/{pipelineId}/runs/{runId} not 200"
    $aTask = Get-Url -Url "$AdminBase/pipelines/$pipelineId/runs/$runId/tasks/$taskId" -TimeoutSec $uiTimeout
    Assert-True ($aTask.StatusCode -eq 200) "Admin UI /pipelines/{pipelineId}/runs/{runId}/tasks/{taskId} not 200"
} else {
    Write-Host "SKIP: Admin UI not reachable at $AdminBase"
}

Write-Host ""
Write-Host "SMOKE_TEST_OK"
