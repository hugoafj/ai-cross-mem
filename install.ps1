#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [ValidateSet("Claude", "Windsurf", "OpenCode", "Copilot", "Antigravity", "GeminiCLI", "Codex", "Cursor", "Kiro")]
    [string]$Integration,
    [string]$Version
)

$ErrorActionPreference = "Stop"
$scriptRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$integrationInstaller = Join-Path $scriptRoot "install-integrations.ps1"
$skillsDirectory = Join-Path $scriptRoot "skills"

if ($PSBoundParameters.ContainsKey("Version") -and -not $Version) {
    throw "Invalid release version: $Version"
}

# A source checkout or installed wheel has the integration assets and can use
# the existing safe installer. A standalone script bootstraps the wheel.
if ($Integration -and -not $Version -and -not $env:AI_CROSS_MEM_VERSION -and
    (Test-Path $integrationInstaller) -and (Test-Path $skillsDirectory)) {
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

    if ($Integration) {
        $name = if ($Integration -eq "GeminiCLI") { "gemini-cli" } else { $Integration.ToLowerInvariant() }
        $pipxBinDirectory = (& $pipxCommand.Source environment --value PIPX_BIN_DIR 2>$null | Out-String).Trim()
        $cliPath = if ($pipxBinDirectory) { Join-Path $pipxBinDirectory "ai-cross-mem.exe" }
        if (-not $cliPath -or -not (Test-Path $cliPath)) {
            $cliCommand = Get-Command ai-cross-mem -ErrorAction SilentlyContinue
            if (-not $cliCommand) {
                throw "CLI installed, but could not install $Integration. Open a new terminal and run ai-cm."
            }
            $cliPath = $cliCommand.Source
        }
        & $cliPath install --integration $name
        if ($LASTEXITCODE -ne 0) { throw "Could not install the $Integration integration." }
    } else {
        Write-Host @'
Installed ai-cross-mem. No IDE or CLI integrations were installed.

Next steps:
  1. Run ai-cm to open the TUI and manage integrations, search memories, or check for updates.
     If the command is not found, run pipx ensurepath and reopen your terminal.
  2. Open IDEs / CLIs, select your tools, choose Save changes, and exit the TUI.
  3. Start a new session in an IDE or CLI you integrated.
  4. Your assistant can save and recall shared memories during chat.
  5. To save a memory explicitly, ask: "Make sure to store this decision in memory."
  6. In a new session, ask: "Why did we decide to implement rate limiting that way?"
'@
    }
} finally {
    Remove-Item -LiteralPath $temporaryDirectory -Recurse -Force
}
