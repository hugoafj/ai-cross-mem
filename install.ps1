#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [ValidateSet("Claude", "Windsurf", "OpenCode", "Copilot", "Antigravity", "GeminiCLI", "Codex", "Cursor", "Kiro", "Both")]
    [string]$Integration = "Both",
    [string]$Version
)

$ErrorActionPreference = "Stop"
$scriptRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$integrationInstaller = Join-Path $scriptRoot "install-integrations.ps1"
$skillsDirectory = Join-Path $scriptRoot "skills"

# A source checkout or installed wheel has the integration assets and can use
# the existing safe installer. A standalone script bootstraps the wheel.
if ((Test-Path $integrationInstaller) -and (Test-Path $skillsDirectory)) {
    & $integrationInstaller -Integration $Integration
    exit $LASTEXITCODE
}

if (-not $Version) {
    $Version = if ($env:AI_CROSS_MEM_VERSION) { $env:AI_CROSS_MEM_VERSION } else { "latest" }
}
if ($Version -eq "latest") {
    $releaseUri = "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/latest"
} else {
    if ($Version -notmatch '^v?\d+\.\d+\.\d+([.-][A-Za-z0-9.-]+)?$') {
        throw "Invalid release version: $Version"
    }
    $releaseUri = "https://api.github.com/repos/hugoafj/ai-cross-mem/releases/tags/$Version"
}

$pipxCommand = Get-Command pipx -ErrorAction SilentlyContinue
if (-not $pipxCommand) {
    throw "pipx is required. Install it from https://pipx.pypa.io/ and retry."
}

$release = Invoke-RestMethod -Uri $releaseUri -Headers @{ "User-Agent" = "ai-cross-mem-installer" }
$wheelAssets = @($release.assets | Where-Object {
    $_.name -like "ai_cross_mem-*.whl"
})
$checksumAssets = @($release.assets | Where-Object { $_.name -eq "checksums.txt" })
if ($wheelAssets.Count -ne 1 -or $checksumAssets.Count -ne 1) {
    throw "The release must contain exactly one ai_cross_mem wheel and checksums.txt."
}
$releaseTag = [string]$release.tag_name
$tagVersion = $releaseTag -replace '^v', ''
$wheelVersionMatch = [regex]::Match(
    $wheelAssets[0].name,
    '^ai_cross_mem-([^-]+)-'
)
if (-not $releaseTag -or -not $wheelVersionMatch.Success -or
    $wheelVersionMatch.Groups[1].Value -ne $tagVersion) {
    throw "The release tag and wheel version do not match."
}

$temporaryDirectory = Join-Path ([System.IO.Path]::GetTempPath()) (
    "ai-cross-mem-install-" + [Guid]::NewGuid().ToString("N")
)
New-Item -ItemType Directory -Path $temporaryDirectory | Out-Null
try {
    $wheelPath = Join-Path $temporaryDirectory $wheelAssets[0].name
    $checksumsPath = Join-Path $temporaryDirectory "checksums.txt"
    Invoke-WebRequest -Uri $wheelAssets[0].browser_download_url -OutFile $wheelPath
    Invoke-WebRequest -Uri $checksumAssets[0].browser_download_url -OutFile $checksumsPath

    $checksumLine = Get-Content $checksumsPath |
        Where-Object { $_ -match ("\s+\*?" + [regex]::Escape($wheelAssets[0].name) + "$") } |
        Select-Object -First 1
    if (-not $checksumLine -or $checksumLine -notmatch '^([A-Fa-f0-9]{64})\s+') {
        throw "No valid SHA256 checksum was found for the release wheel."
    }
    $expectedHash = $Matches[1].ToLowerInvariant()
    $actualHash = (Get-FileHash -LiteralPath $wheelPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) {
        throw "SHA256 verification failed; refusing to install the wheel."
    }

    Write-Host "Latest release $releaseTag detected; installing its verified wheel."
    & $pipxCommand.Source install --force $wheelPath
    if ($LASTEXITCODE -ne 0) {
        throw "pipx could not install ai-cross-mem."
    }

    if ($PSBoundParameters.ContainsKey("Integration")) {
        $cliArguments = @("install", "--integration", $Integration.ToLowerInvariant())
    } else {
        $cliArguments = @("install")
    }
    $pipxBinDirectory = (& $pipxCommand.Source environment --value PIPX_BIN_DIR 2>$null | Out-String).Trim()
    $cliPath = Join-Path $pipxBinDirectory "ai-cross-mem.exe"
    if (-not (Test-Path $cliPath)) {
        $cliCommand = Get-Command ai-cross-mem -ErrorAction SilentlyContinue
        if ($cliCommand) { $cliPath = $cliCommand.Source }
    }
    if (Test-Path $cliPath) {
        & $cliPath @cliArguments
    } else {
        Write-Host "Installed ai-cross-mem. Open a new terminal and run: ai-cross-mem install"
    }
} finally {
    Remove-Item -LiteralPath $temporaryDirectory -Recurse -Force
}
