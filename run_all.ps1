param(
	[Parameter(Mandatory = $false)]
	[string]$EnvPath,

	[Parameter(Mandatory = $false)]
	[string]$LogsDir,

	[Parameter(Mandatory = $false)]
	[switch]$KillExisting,

	[Parameter(Mandatory = $false)]
	[switch]$NoKillExisting,

	[Parameter(Mandatory = $false)]
	[switch]$SkipApi,

	[Parameter(Mandatory = $false)]
	[switch]$SkipUsersUi,

	[Parameter(Mandatory = $false)]
	[switch]$SkipAdminDashboard
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $PSBoundParameters.ContainsKey("EnvPath") -or [string]::IsNullOrWhiteSpace($EnvPath)) {
	$EnvPath = Join-Path $RepoRoot ".env"
}
if (-not $PSBoundParameters.ContainsKey("LogsDir") -or [string]::IsNullOrWhiteSpace($LogsDir)) {
	$LogsDir = Join-Path $RepoRoot "logs"
}

function Write-Section([string]$message) {
	Write-Host ""
	Write-Host $message
}

function Tail-File([string]$path, [int]$lines = 80) {
	if (Test-Path -LiteralPath $path) {
		Write-Host "--- tail($lines): $path ---"
		Get-Content -LiteralPath $path -Tail $lines
	}
}

function Get-PortOwner([int]$port) {
	try {
		$conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
		if ($null -eq $conn) { return $null }
		$proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
		if ($null -eq $proc) { return "pid=$($conn.OwningProcess)" }
		return "$($proc.ProcessName) (pid=$($proc.Id))"
	} catch {
		return $null
	}
}

function Stop-PortOwner([int]$port) {
	try {
		$conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
		if ($null -eq $conn) { return $false }
		$pidToStop = [int]$conn.OwningProcess
		try {
			Stop-Process -Id $pidToStop -Force -ErrorAction SilentlyContinue
			Start-Sleep -Milliseconds 300
			return $true
		} catch {
			return $false
		}
	} catch {
		return $false
	}
}

function Get-ProcessStartTimeIso($proc) {
	try {
		return $proc.StartTime.ToString("o")
	} catch {
		return $null
	}
}

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null

Write-Section "=== AlgBlogs local dev launcher ==="

# Load root .env once for the whole dev stack.
try {
	& (Join-Path $RepoRoot "scripts\load_env.ps1") -Path $EnvPath -Quiet
	Write-Host "Loaded env from: $EnvPath"
} catch {
	Write-Warning "Could not load env file at $EnvPath. Local API/UI can still run, but cloud integrations may fail. Details: $($_.Exception.Message)"
}

# Always stop what the previous launcher run started (best-effort).
try {
	$stopScript = Join-Path $RepoRoot "stop_all.ps1"
	if (Test-Path -LiteralPath $stopScript) {
		& $stopScript -Force -LogsDir $LogsDir
	}
} catch {
	# Best-effort; ignore.
}

# Resolve executables explicitly.
$pythonExe = (Get-Command python -ErrorAction Stop).Source
$npmExe = (Get-Command npm -ErrorAction SilentlyContinue)

# Default behavior: stop/kill conflicting processes so reruns are reliable.
if (-not $NoKillExisting) {
	Write-Section "Stopping any existing dev servers (default)..."
	# 1) Kill anything already listening on our known ports.
	foreach ($p in @(8000, 3000, 3001)) {
		$owner = Get-PortOwner $p
		if ($owner) {
			Write-Host "- Clearing port $p (was: $owner)"
			[void](Stop-PortOwner $p)
		}
	}
	# 2) Optionally kill common dev processes.
	try { Get-Process python,python3,uvicorn -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue } catch { }
	try { Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue } catch { }
} elseif ($KillExisting) {
	# Backwards-compatible flag (kept), but default is already to stop.
	Write-Section "Stopping running Python/Node processes (-KillExisting)..."
	try { Get-Process python,python3,uvicorn -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue } catch { }
	try { Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue } catch { }
} else {
	Write-Host "Not stopping any existing Python/Node processes (-NoKillExisting)."
}

$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$started = @()

$stateLatestPath = Join-Path $LogsDir "run_all.latest.json"
$stateStampedPath = Join-Path $LogsDir ("run_all.{0}.json" -f $ts)

function Save-LauncherState([object[]]$services, [switch]$Final) {
	$state = [pscustomobject]@{
		Timestamp = (Get-Date).ToString("o")
		LogsDir = $LogsDir
		Services = $services
	}

	$state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $stateLatestPath -Encoding UTF8
	if ($Final) {
		$state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $stateStampedPath -Encoding UTF8
	}
}

if (-not $SkipApi) {
	Write-Section "Starting API (http://localhost:8000)..."
	$owner = Get-PortOwner 8000
	if ($owner) { Write-Warning "Port 8000 already in use by: $owner" }

	$apiOut = Join-Path $LogsDir "api.$ts.out.log"
	$apiErr = Join-Path $LogsDir "api.$ts.err.log"
	$p = Start-Process -NoNewWindow -PassThru -FilePath $pythonExe -WorkingDirectory (Join-Path $RepoRoot "api") -ArgumentList @(
		"-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"
	) -RedirectStandardOutput $apiOut -RedirectStandardError $apiErr

	Start-Sleep -Seconds 2
	if ($p.HasExited) {
		Write-Error "API failed to start (exit=$($p.ExitCode)). See logs below."
		Tail-File $apiErr 120
		throw "API failed to start"
	}
	$started += [pscustomobject]@{ Name = "api"; Pid = $p.Id; StartTime = (Get-ProcessStartTimeIso $p); Out = $apiOut; Err = $apiErr; Url = "http://localhost:8000/docs" }
	Save-LauncherState $started
}

if (-not $SkipUsersUi) {
	Write-Section "Starting users UI (http://localhost:3000)..."
	if (-not $npmExe) { throw "npm not found in PATH. Install Node.js and try again." }

	$owner = Get-PortOwner 3000
	if ($owner) { Write-Warning "Port 3000 already in use by: $owner" }

	$usersOut = Join-Path $LogsDir "users_ui.$ts.out.log"
	$usersErr = Join-Path $LogsDir "users_ui.$ts.err.log"
	$p = Start-Process -NoNewWindow -PassThru -FilePath "cmd.exe" -WorkingDirectory (Join-Path $RepoRoot "users_ui") -ArgumentList @(
		"/c", "npm", "run", "dev"
	) -RedirectStandardOutput $usersOut -RedirectStandardError $usersErr

	Start-Sleep -Seconds 2
	if ($p.HasExited) {
		Write-Error "Users UI failed to start (exit=$($p.ExitCode)). See logs below."
		Tail-File $usersErr 120
		throw "Users UI failed to start"
	}
	$started += [pscustomobject]@{ Name = "users_ui"; Pid = $p.Id; StartTime = (Get-ProcessStartTimeIso $p); Out = $usersOut; Err = $usersErr; Url = "http://localhost:3000" }
	Save-LauncherState $started
}

if (-not $SkipAdminDashboard) {
	Write-Section "Starting admin dashboard (http://localhost:3001)..."
	if (-not $npmExe) { throw "npm not found in PATH. Install Node.js and try again." }

	$owner = Get-PortOwner 3001
	if ($owner) { Write-Warning "Port 3001 already in use by: $owner" }

	$adminOut = Join-Path $LogsDir "admin_dashboard.$ts.out.log"
	$adminErr = Join-Path $LogsDir "admin_dashboard.$ts.err.log"
	$p = Start-Process -NoNewWindow -PassThru -FilePath "cmd.exe" -WorkingDirectory (Join-Path $RepoRoot "admin_dashboard") -ArgumentList @(
		"/c", "npm", "run", "dev"
	) -RedirectStandardOutput $adminOut -RedirectStandardError $adminErr

	Start-Sleep -Seconds 2
	if ($p.HasExited) {
		Write-Error "Admin dashboard failed to start (exit=$($p.ExitCode)). See logs below."
		Tail-File $adminErr 120
		throw "Admin dashboard failed to start"
	}
	$started += [pscustomobject]@{ Name = "admin_dashboard"; Pid = $p.Id; StartTime = (Get-ProcessStartTimeIso $p); Out = $adminOut; Err = $adminErr; Url = "http://localhost:3001" }
	Save-LauncherState $started
}

Save-LauncherState $started -Final

Write-Section "Running"
foreach ($svc in $started) {
	Write-Host ("- {0} (pid={1}) -> {2}" -f $svc.Name, $svc.Pid, $svc.Url)
}

Write-Host ""
Write-Host "Logs: $LogsDir"
Write-Host "If something looks blank in the browser, check the latest *.err.log file."
Write-Host "To stop only what this launcher started: .\\stop_all.ps1"
