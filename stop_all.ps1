param(
	[Parameter(Mandatory = $false)]
	[string]$LogsDir,

	[Parameter(Mandatory = $false)]
	[switch]$Force
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $PSBoundParameters.ContainsKey("LogsDir") -or [string]::IsNullOrWhiteSpace($LogsDir)) {
	$LogsDir = Join-Path $RepoRoot "logs"
}

function Write-Section([string]$message) {
	Write-Host ""
	Write-Host $message
}

function Get-ProcessStartTimeIso($proc) {
	try {
		return $proc.StartTime.ToString("o")
	} catch {
		return $null
	}
}

$statePath = Join-Path $LogsDir "run_all.latest.json"
if (-not (Test-Path -LiteralPath $statePath)) {
	Write-Host "No launcher state file found at: $statePath"
	Write-Host "Nothing to stop. Run .\\run_all.ps1 first."
	return
}

$raw = Get-Content -LiteralPath $statePath -Raw
$state = $raw | ConvertFrom-Json

if ($null -eq $state -or $null -eq $state.Services -or $state.Services.Count -eq 0) {
	Write-Host "Launcher state file exists, but no services were recorded."
	return
}

Write-Section "Stopping AlgBlogs services started by launcher"
Write-Host "State: $statePath"

$stopped = 0
$skipped = 0
foreach ($svc in $state.Services) {
	$procId = [int]$svc.Pid
	$name = [string]$svc.Name
	$expectedStart = $svc.StartTime

	$proc = $null
	try { $proc = Get-Process -Id $procId -ErrorAction Stop } catch { $proc = $null }

	if ($null -eq $proc) {
		Write-Host ("- {0}: not running (pid={1})" -f $name, $procId)
		$skipped++
		continue
	}

	if ($expectedStart) {
		$actualStart = Get-ProcessStartTimeIso $proc
		if ($actualStart -and $actualStart -ne $expectedStart) {
			Write-Warning ("Skipping {0}: pid {1} has different start time (expected {2}, actual {3})" -f $name, $procId, $expectedStart, $actualStart)
			$skipped++
			continue
		}
	}

	Write-Host ("- Stopping {0} (pid={1})" -f $name, $procId)
	try {
		if ($Force) {
			Stop-Process -Id $procId -Force -ErrorAction Stop
		} else {
			Stop-Process -Id $procId -ErrorAction Stop
		}
		$stopped++
	} catch {
		Write-Warning ("Failed to stop {0} (pid={1}): {2}" -f $name, $procId, $_.Exception.Message)
	}
}

$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$archived = Join-Path $LogsDir ("run_all.latest.stopped.{0}.json" -f $ts)
try {
	Move-Item -LiteralPath $statePath -Destination $archived -Force
	Write-Host ""
	Write-Host "Archived state to: $archived"
} catch {
	Write-Warning "Could not archive state file: $($_.Exception.Message)"
}

Write-Host ""
Write-Host ("Stopped: {0}; Skipped: {1}" -f $stopped, $skipped)
