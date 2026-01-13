param(
    [Parameter(Mandatory = $false)]
    [string]$Path = ".env",

    [Parameter(Mandatory = $false)]
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Path)) {
    throw "Env file not found: $Path"
}

function Normalize-EnvValue([string]$value) {
    $v = $value.Trim()
    if (($v.StartsWith('"') -and $v.EndsWith('"')) -or ($v.StartsWith("'") -and $v.EndsWith("'"))) {
        return $v.Substring(1, $v.Length - 2)
    }
    return $v
}

$raw = Get-Content -LiteralPath $Path -Encoding UTF8
$loadedKeys = New-Object System.Collections.Generic.List[string]

foreach ($line in $raw) {
    $trim = $line.Trim()
    if ($trim.Length -eq 0) { continue }
    if ($trim.StartsWith('#')) { continue }

    $idx = $trim.IndexOf('=')
    if ($idx -lt 1) { continue }

    $key = $trim.Substring(0, $idx).Trim()
    $value = Normalize-EnvValue ($trim.Substring($idx + 1))

    # Accept common variants from .env and map to what AWS/Terraform expect.
    switch -Regex ($key) {
        '^(aws_access_key|aws_access_key_id)$' { $key = 'AWS_ACCESS_KEY_ID' }
        '^(aws_secret_key|aws_secret_access_key)$' { $key = 'AWS_SECRET_ACCESS_KEY' }
        '^aws_region$' { $key = 'AWS_REGION' }
        '^aws_profile$' { $key = 'AWS_PROFILE' }
        '^databricks_host$' { $key = 'DATABRICKS_HOST' }
        '^databricks_token$' { $key = 'DATABRICKS_TOKEN' }
    }

    # Set for current PowerShell session (dynamic name)
    Set-Item -Path ("Env:{0}" -f $key) -Value $value
    $loadedKeys.Add($key) | Out-Null
}

if (-not $Quiet) {
    $loadedKeys | Sort-Object -Unique | ForEach-Object { "Set env: $($_)" }
}
