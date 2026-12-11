#!/usr/bin/env pwsh
<#
.SYNOPSIS
    ai-cross-mem installer for Windows/Mac/Linux

.DESCRIPTION
    Installs the ai-cross-mem shared memory system:
    - Creates the memory directory in ~/Documents/ai-cross-mem/
    - Installs only the selected integration: Claude, Windsurf, or Both
    - Preserves existing configuration and registers the selected hook

.PARAMETER Verbose
    Shows detailed information during installation

.EXAMPLE
    .\install.ps1
    .\install.ps1 -Verbose
#>

[CmdletBinding()]
param(
    [switch]$VerboseMode,
    [ValidateSet("Claude", "Windsurf", "OpenCode", "Copilot", "Antigravity", "GeminiCLI", "Codex", "Cursor", "Kiro", "Both")]
    [string]$Integration = "Both"
)

# Output colors
function Write-Success { param($msg) Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-Info { param($msg) Write-Host "-> $msg" -ForegroundColor Cyan }
function Write-Warning { param($msg) Write-Host "[!] $msg" -ForegroundColor Yellow }
function Write-ErrorMsg { param($msg) Write-Host "[X] $msg" -ForegroundColor Red }
function Copy-SkillTree {
    param([string]$Source, [string]$Destination)
    Get-ChildItem -Path $Source -Recurse -File |
        Where-Object {
            $_.FullName -notmatch '[\\/]+__pycache__([\\/]|$)' -and
            $_.Extension -notin @('.pyc', '.pyo', '.pyd')
        } |
        ForEach-Object {
            $relativePath = $_.FullName.Substring($Source.Length).TrimStart('\', '/')
            $targetPath = Join-Path $Destination $relativePath
            $targetParent = Split-Path $targetPath -Parent
            if (-not (Test-Path $targetParent)) {
                New-Item -ItemType Directory -Force -Path $targetParent | Out-Null
            }
            Copy-Item -Path $_.FullName -Destination $targetPath -Force
        }
    Get-ChildItem -Path $Destination -Recurse -Directory -Force |
        Where-Object { $_.Name -eq "__pycache__" } |
        ForEach-Object {
            if (-not (Get-ChildItem -Path $_.FullName -Force | Select-Object -First 1)) {
                Remove-Item -Path $_.FullName -Force
            }
        }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  ai-cross-mem: Shared Memory System" -ForegroundColor Cyan
Write-Host "  Installer v1.0.0" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check that Python is installed
Write-Info "Checking Python..."
$pythonCmd = $null
foreach ($cmd in @('python', 'python3')) {
    try {
        $version = & $cmd --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pythonCmd = $cmd
            Write-Success "Python found: $version"
            break
        }
    } catch {}
}

if (-not $pythonCmd) {
    Write-ErrorMsg "Python not found. Install Python 3.7+ from https://www.python.org/downloads/"
    exit 1
}

# 2. Detect paths based on the OS
Write-Info "Detecting operating system..."
if ($IsWindows -or $env:OS -match "Windows") {
    $homeDir = $env:USERPROFILE
    $os = "Windows"
} else {
    $homeDir = $env:HOME
    if ($IsMacOS) {
        $os = "macOS"
    } else {
        $os = "Linux"
    }
}
Write-Success "System: $os"
Write-Success "Home: $homeDir"

# Important paths
$memoryBase = Join-Path (Join-Path $homeDir "Documents") "ai-cross-mem"
$claudeSkills = Join-Path (Join-Path (Join-Path $homeDir ".claude") "skills") "ai-cross-mem"
$claudeAgents = Join-Path (Join-Path $homeDir ".claude") "AGENTS.md"
$claudeMd = Join-Path (Join-Path $homeDir ".claude") "CLAUDE.md"
$windsurfSkills = Join-Path (Join-Path (Join-Path (Join-Path $homeDir ".codeium") "windsurf") "skills") "ai-cross-mem"
$windsurfAgents = Join-Path (Join-Path (Join-Path $homeDir ".codeium") "windsurf") "AGENTS.md"
$opencodeBase = Join-Path (Join-Path $homeDir ".config") "opencode"
$opencodeSkills = Join-Path (Join-Path $opencodeBase "skills") "ai-cross-mem"
$opencodeAgents = Join-Path $opencodeBase "AGENTS.md"
$copilotSkills = Join-Path (Join-Path (Join-Path $homeDir ".copilot") "skills") "ai-cross-mem"
$copilotInstructionsDir = Join-Path (Join-Path $homeDir ".copilot") "instructions"
$copilotInstructions = Join-Path $copilotInstructionsDir "ai-cross-mem.instructions.md"
$antigravityBase = Join-Path $homeDir ".gemini"
$antigravityAppSkills = Join-Path (Join-Path (Join-Path $antigravityBase "config") "skills") "ai-cross-mem"
$antigravityCliSkills = Join-Path (Join-Path (Join-Path $antigravityBase "antigravity-cli") "skills") "ai-cross-mem"
$antigravityAgents = Join-Path $antigravityBase "AGENTS.md"
$geminiCliSkills = Join-Path (Join-Path $antigravityBase "skills") "ai-cross-mem"
$geminiCliContext = Join-Path $antigravityBase "GEMINI.md"
$codexSkills = Join-Path (Join-Path (Join-Path $homeDir ".agents") "skills") "ai-cross-mem"
$codexBase = Join-Path $homeDir ".codex"
$codexAgents = Join-Path $codexBase "AGENTS.md"
$cursorSkills = Join-Path (Join-Path (Join-Path $homeDir ".cursor") "skills") "ai-cross-mem"
$kiroSkills = Join-Path (Join-Path (Join-Path $homeDir ".kiro") "skills") "ai-cross-mem"
$kiroSteering = Join-Path (Join-Path $homeDir ".kiro") "steering\AGENTS.md"

$projectRoot = $PSScriptRoot
$stateScript = Join-Path $projectRoot "install_state.py"
& $pythonCmd $stateScript begin
if ($LASTEXITCODE -ne 0) {
    Write-ErrorMsg "Could not record pre-install state; aborting before changes."
    exit 1
}

# 3. Create the memory directory
Write-Info "Creating memory directory..."
if (Test-Path $memoryBase) {
    Write-Success "Directory already exists: $memoryBase"
} else {
    New-Item -ItemType Directory -Force -Path $memoryBase | Out-Null
    Write-Success "Created: $memoryBase"
}

# 4. Copy the skill to Claude
if ($Integration -in @("Claude", "Both")) {
Write-Info "Installing skill for Claude Code..."
$sourceSkill = Join-Path (Join-Path (Join-Path $projectRoot "skills") "claude") "ai-cross-mem"
if (Test-Path $sourceSkill) {
    # Create the parent directory if it does not exist
    $claudeSkillsParent = Split-Path $claudeSkills -Parent
    if (-not (Test-Path $claudeSkillsParent)) {
        New-Item -ItemType Directory -Force -Path $claudeSkillsParent | Out-Null
    }

    # Copy skill
    if (-not (Test-Path $claudeSkills)) {
        New-Item -ItemType Directory -Force -Path $claudeSkills | Out-Null
    }
    Copy-SkillTree -Source $sourceSkill -Destination $claudeSkills
    Write-Success "Skill copied to: $claudeSkills"

    # Verify that the scripts work
    $testScript = Join-Path (Join-Path $claudeSkills "scripts") "save_memory.py"
    if (Test-Path $testScript) {
        try {
            & $pythonCmd -B $testScript --help | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Python scripts verified"
            }
        } catch {
            Write-Warning "Could not verify Python scripts"
        }
    }
} else {
    Write-ErrorMsg "Claude skill not found at: $sourceSkill"
}
}

# 5. Copy the skill to Windsurf (if installed)
Write-Info "Checking Windsurf/Devin..."
$windsurfBase = Join-Path (Join-Path $homeDir ".codeium") "windsurf"
if ($Integration -in @("Windsurf", "Both")) {
    New-Item -ItemType Directory -Force -Path $windsurfBase | Out-Null
    Write-Info "Windsurf found, installing skill..."
    $sourceWindsurf = Join-Path (Join-Path (Join-Path $projectRoot "skills") "windsurf") "ai-cross-mem"

    if (Test-Path $sourceWindsurf) {
        $windsurfSkillsParent = Split-Path $windsurfSkills -Parent
        if (-not (Test-Path $windsurfSkillsParent)) {
            New-Item -ItemType Directory -Force -Path $windsurfSkillsParent | Out-Null
        }
        if (-not (Test-Path $windsurfSkills)) {
            New-Item -ItemType Directory -Force -Path $windsurfSkills | Out-Null
        }
        Copy-SkillTree -Source $sourceWindsurf -Destination $windsurfSkills
        Write-Success "Skill copied to: $windsurfSkills"
    } else {
        Write-ErrorMsg "Windsurf skill not found at: $sourceWindsurf"
        exit 1
    }
} else {
    Write-Warning "Windsurf not found, skipping..."
}

# 6. Handle the global Claude AGENTS.md (do NOT overwrite)
if ($Integration -in @("Claude", "Both")) {
Write-Info "Configuring global AGENTS.md for Claude..."
$agentsContent = Get-Content (Join-Path (Join-Path (Join-Path $projectRoot "config") "claude") "AGENTS.md") -Raw
$agentsContent = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$agentsContent`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"

if (Test-Path $claudeAgents) {
    # File exists, check whether it already has ai-cross-mem
    $existing = Get-Content $claudeAgents -Raw
    if ($existing -match "ai-cross-mem: Shared Memory System") {
        Write-Warning "AGENTS.md already contains ai-cross-mem, skipping..."
    } else {
        # Append to the end, with a backup
        $backup = "$claudeAgents.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item $claudeAgents $backup
        Write-Success "Backup created: $backup"

        Add-Content -Path $claudeAgents -Value "`n`n$agentsContent"
        Write-Success "ai-cross-mem added to existing AGENTS.md"
    }
} else {
    # Create new
    $claudeDir = Split-Path $claudeAgents -Parent
    if (-not (Test-Path $claudeDir)) {
        New-Item -ItemType Directory -Force -Path $claudeDir | Out-Null
    }
    Set-Content -Path $claudeAgents -Value $agentsContent
    Write-Success "AGENTS.md created: $claudeAgents"
}
}

# 7. Handle the global CLAUDE.md (do NOT overwrite)
if ($Integration -in @("Claude", "Both")) {
Write-Info "Configuring global CLAUDE.md for Claude..."
$claudeMdContent = Get-Content (Join-Path (Join-Path (Join-Path $projectRoot "config") "claude") "CLAUDE.md") -Raw
$claudeMdContent = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$claudeMdContent`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"

if (Test-Path $claudeMd) {
    # File exists, check whether it already references AGENTS.md
    $existing = Get-Content $claudeMd -Raw

    if ($existing -match "ai-cross-mem") {
        Write-Warning "CLAUDE.md already contains ai-cross-mem, skipping..."
    } elseif ($existing -match "@.*AGENTS\.md") {
        Write-Success "CLAUDE.md already references AGENTS.md"
    } else {
        # Add a reference to AGENTS.md
        $backup = "$claudeMd.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item $claudeMd $backup
        Write-Success "Backup created: $backup"

        # Append to the end
        Add-Content -Path $claudeMd -Value "`n`n$claudeMdContent"
        Write-Success "ai-cross-mem added to existing CLAUDE.md"
    }
} else {
    # Create new
    Set-Content -Path $claudeMd -Value $claudeMdContent
    Write-Success "CLAUDE.md created: $claudeMd"
}
}

# 8. Handle the Windsurf AGENTS.md (if applicable)
if ($Integration -in @("Windsurf", "Both")) {
    New-Item -ItemType Directory -Force -Path $windsurfBase | Out-Null
    $windsurfHookDir = Join-Path $windsurfBase "ai-cross-mem"
    New-Item -ItemType Directory -Force -Path $windsurfHookDir | Out-Null
    Copy-Item (Join-Path (Join-Path (Join-Path $projectRoot "hooks") "windsurf") "check_memory.py") $windsurfHookDir -Force
    $windsurfHookConfig = Join-Path (Join-Path (Join-Path $projectRoot "hooks") "windsurf") "configure.py"
    & $pythonCmd $windsurfHookConfig
    if ($LASTEXITCODE -ne 0) { Write-ErrorMsg "Could not configure Windsurf hook."; exit 1 }
    Write-Info "Configuring AGENTS.md for Windsurf..."
    $windsurfAgentsSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "windsurf") "AGENTS.md"

    if (Test-Path $windsurfAgentsSource) {
        $windsurfAgentsContent = Get-Content $windsurfAgentsSource -Raw
        $windsurfAgentsContent = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$windsurfAgentsContent`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"

        if (Test-Path $windsurfAgents) {
            $existing = Get-Content $windsurfAgents -Raw
            if ($existing -match "ai-cross-mem") {
                Write-Warning "Windsurf AGENTS.md already contains ai-cross-mem"
            } else {
                $backup = "$windsurfAgents.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
                Copy-Item $windsurfAgents $backup
                Add-Content -Path $windsurfAgents -Value "`n`n$windsurfAgentsContent"
                Write-Success "ai-cross-mem added to Windsurf AGENTS.md"
            }
        } else {
            Set-Content -Path $windsurfAgents -Value $windsurfAgentsContent
            Write-Success "Windsurf AGENTS.md created"
        }
    } else {
        Write-Warning "Windsurf configuration not available yet (TODO)"
    }
}

# Install OpenCode's independent skill and global instructions.
if ($Integration -eq "OpenCode") {
    $sourceOpenCode = Join-Path (Join-Path (Join-Path $projectRoot "skills") "opencode") "ai-cross-mem"
    if (-not (Test-Path $sourceOpenCode)) {
        Write-ErrorMsg "OpenCode skill not found at: $sourceOpenCode"
        exit 1
    }
    New-Item -ItemType Directory -Force -Path $opencodeSkills | Out-Null
    Copy-SkillTree -Source $sourceOpenCode -Destination $opencodeSkills
    $openCodeAgentsSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "opencode") "AGENTS.md"
    $openCodeAgentsContent = (Get-Content $openCodeAgentsSource -Raw).TrimEnd()
    $openCodeAgentsContent = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$openCodeAgentsContent`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"
    if (Test-Path $opencodeAgents) {
        $existing = Get-Content $opencodeAgents -Raw
        $managedBlockPattern = '(?s)<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->.*?<!-- END AI-CROSS-MEM MANAGED BLOCK -->'
        if ($existing -match $managedBlockPattern) {
            $updated = [regex]::Replace(
                $existing,
                $managedBlockPattern,
                [System.Text.RegularExpressions.MatchEvaluator]{ param($match) $openCodeAgentsContent },
                1
            )
            Set-Content -Path $opencodeAgents -Value $updated -Encoding UTF8 -NoNewline
        } elseif ($existing -notmatch "ai-cross-mem: Shared Memory System") {
            Copy-Item $opencodeAgents "$opencodeAgents.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Add-Content -Path $opencodeAgents -Value "`n`n$openCodeAgentsContent"
        }
    } else {
        New-Item -ItemType Directory -Force -Path $opencodeBase | Out-Null
        Set-Content -Path $opencodeAgents -Value $openCodeAgentsContent -Encoding ASCII
    }
}

# Install GitHub Copilot's personal skill, available across VS Code workspaces.
if ($Integration -eq "Copilot") {
    $sourceCopilot = Join-Path (Join-Path (Join-Path $projectRoot "skills") "copilot") "ai-cross-mem"
    if (-not (Test-Path $sourceCopilot)) {
        Write-ErrorMsg "Copilot skill not found at: $sourceCopilot"
        exit 1
    }
    New-Item -ItemType Directory -Force -Path $copilotSkills | Out-Null
    Copy-SkillTree -Source $sourceCopilot -Destination $copilotSkills
    Write-Success "Copilot personal skill copied to: $copilotSkills"
    $sourceInstructions = Join-Path (Join-Path (Join-Path $projectRoot "config") "copilot") "ai-cross-mem.instructions.md"
    if (-not (Test-Path $sourceInstructions)) {
        Write-ErrorMsg "Copilot instructions not found at: $sourceInstructions"
        exit 1
    }
    New-Item -ItemType Directory -Force -Path $copilotInstructionsDir | Out-Null
    Copy-Item -Path $sourceInstructions -Destination $copilotInstructions -Force
    Write-Success "Copilot global instructions copied to: $copilotInstructions"
}

# Install Antigravity's IDE/app and CLI skills plus shared global rules.
if ($Integration -eq "Antigravity") {
    $sourceAntigravity = Join-Path (Join-Path (Join-Path $projectRoot "skills") "antigravity") "ai-cross-mem"
    if (-not (Test-Path $sourceAntigravity)) {
        Write-ErrorMsg "Antigravity skill not found at: $sourceAntigravity"
        exit 1
    }
    New-Item -ItemType Directory -Force -Path $antigravityAppSkills | Out-Null
    New-Item -ItemType Directory -Force -Path $antigravityCliSkills | Out-Null
    Copy-SkillTree -Source $sourceAntigravity -Destination $antigravityAppSkills
    Copy-SkillTree -Source $sourceAntigravity -Destination $antigravityCliSkills

    $agentsSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "antigravity") "AGENTS.md"
    $agentsContent = Get-Content $agentsSource -Raw
    $agentsContent = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$agentsContent`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"
    if (Test-Path $antigravityAgents) {
        $existing = Get-Content $antigravityAgents -Raw
        if ($existing -notmatch "ai-cross-mem: Shared Memory System") {
            Copy-Item $antigravityAgents "$antigravityAgents.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Add-Content -Path $antigravityAgents -Value "`n`n$agentsContent"
        }
    } else {
        New-Item -ItemType Directory -Force -Path $antigravityBase | Out-Null
        Set-Content -Path $antigravityAgents -Value $agentsContent -Encoding ASCII
    }
    Write-Success "Antigravity skills installed for IDE/app and CLI"
}

# Install Gemini CLI's user skill and global context instructions.
if ($Integration -eq "GeminiCLI") {
    $sourceGeminiCLI = Join-Path (Join-Path (Join-Path $projectRoot "skills") "gemini-cli") "ai-cross-mem"
    if (-not (Test-Path $sourceGeminiCLI)) {
        Write-ErrorMsg "Gemini CLI skill not found at: $sourceGeminiCLI"
        exit 1
    }
    New-Item -ItemType Directory -Force -Path $geminiCliSkills | Out-Null
    Copy-SkillTree -Source $sourceGeminiCLI -Destination $geminiCliSkills
    $geminiContextSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "gemini-cli") "GEMINI.md"
    if (Test-Path $geminiCliContext) {
        $existing = Get-Content $geminiCliContext -Raw
        if ($existing -notmatch "ai-cross-mem: Shared Memory System") {
            Copy-Item $geminiCliContext "$geminiCliContext.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
            Add-Content -Path $geminiCliContext -Value "`n`n<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$(Get-Content $geminiContextSource -Raw)`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"
        }
    } else {
        Set-Content -Path $geminiCliContext -Value "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$(Get-Content $geminiContextSource -Raw)`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->" -Encoding UTF8
    }
    Write-Success "Gemini CLI global skill and context installed"
}

foreach ($integrationName in @("Codex", "Cursor", "Kiro")) {
    if ($Integration -ne $integrationName) { continue }
    $sourceSkill = Join-Path (Join-Path (Join-Path $projectRoot "skills") $integrationName.ToLowerInvariant()) "ai-cross-mem"
    if (-not (Test-Path $sourceSkill)) {
        Write-ErrorMsg "$integrationName skill not found at: $sourceSkill"
        exit 1
    }
    if ($integrationName -eq "Codex") {
        $destinationSkill = $codexSkills
        $contextPath = $codexAgents
        $contextSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "codex") "AGENTS.md"
    } elseif ($integrationName -eq "Cursor") {
        $destinationSkill = $cursorSkills
    } else {
        $destinationSkill = $kiroSkills
        $contextPath = $kiroSteering
        $contextSource = Join-Path (Join-Path (Join-Path $projectRoot "config") "kiro") "AGENTS.md"
    }
    New-Item -ItemType Directory -Force -Path $destinationSkill | Out-Null
    Copy-SkillTree -Source $sourceSkill -Destination $destinationSkill
    if ($integrationName -ne "Cursor") {
        $contextText = "<!-- BEGIN AI-CROSS-MEM MANAGED BLOCK -->`n$(Get-Content $contextSource -Raw)`n<!-- END AI-CROSS-MEM MANAGED BLOCK -->"
        if (Test-Path $contextPath) {
            $existingContext = Get-Content $contextPath -Raw
            if ($existingContext -notmatch "ai-cross-mem: Shared Memory System") {
                Copy-Item $contextPath "$contextPath.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
                Add-Content -Path $contextPath -Value "`n`n$contextText"
            }
        } else {
            New-Item -ItemType Directory -Force -Path (Split-Path $contextPath -Parent) | Out-Null
            Set-Content -Path $contextPath -Value $contextText -Encoding UTF8
        }
    }
    Write-Success "$integrationName skill and global instructions installed"
}

# 9. Copy the check_memory.py hook and register it in Claude's settings.json
if ($Integration -in @("Claude", "Both")) {
Write-Info "Installing Claude automatic review hook..."
$hookScript = Join-Path (Join-Path $projectRoot "hooks") "scripts"
$hookScript = Join-Path $hookScript "check_memory.py"
if ($Integration -in @("Claude", "Both") -and (Test-Path $hookScript)) {
    $claudeHooksDir = Join-Path (Join-Path (Join-Path $homeDir ".claude") "skills") "ai-cross-mem"
    $claudeHooksDir = Join-Path $claudeHooksDir "hooks"
    if (-not (Test-Path $claudeHooksDir)) {
        New-Item -ItemType Directory -Force -Path $claudeHooksDir | Out-Null
    }
    Copy-Item -Path $hookScript -Destination $claudeHooksDir -Force
    Write-Success "Hook copied to: $claudeHooksDir"

    $hookConfigPath = Join-Path (Join-Path $projectRoot "hooks") "claude"
    $hookConfig = Get-Content (Join-Path $hookConfigPath "hooks.json") -Raw | ConvertFrom-Json
    $claudeSettings = Join-Path (Join-Path $homeDir ".claude") "settings.json"
    if (Test-Path $claudeSettings) {
        $settings = Get-Content $claudeSettings -Raw | ConvertFrom-Json
        $backup = "$claudeSettings.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item $claudeSettings $backup
        Write-Success "Backup created: $backup"
    } else {
        $settings = [pscustomobject]@{}
    }

    if (-not $settings.PSObject.Properties['hooks']) {
        $settings | Add-Member -NotePropertyName hooks -NotePropertyValue ([pscustomobject]@{})
    }
    if (-not $settings.hooks.PSObject.Properties['PostToolUse']) {
        $settings.hooks | Add-Member -NotePropertyName PostToolUse -NotePropertyValue @()
    }

    $registered = @($settings.hooks.PostToolUse) | Where-Object { $_.hooks.command -like '*check_memory.py*' }
    if ($registered) {
        Write-Warning "Hook already registered in settings.json, skipping..."
    } else {
        $settings.hooks.PostToolUse = @($settings.hooks.PostToolUse) + @($hookConfig.hooks.PostToolUse)
        $settings | ConvertTo-Json -Depth 20 | Set-Content -Path $claudeSettings -Encoding UTF8
        Write-Success "Hook registered in settings.json"
    }
} else {
    Write-Warning "Hook script not found"
}
}

# 10. Installation summary
& $pythonCmd $stateScript capture
if ($LASTEXITCODE -ne 0) {
    Write-ErrorMsg "Installation completed, but its ownership manifest could not be saved."
    exit 1
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  [OK] Installation Complete" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

Write-Host "Installed files:" -ForegroundColor Cyan
Write-Host "  -> Memories: $memoryBase" -ForegroundColor White
if ($Integration -in @("Claude", "Both")) {
    Write-Host "  -> Claude skill: $claudeSkills" -ForegroundColor White
    Write-Host "  -> Claude config: $claudeAgents" -ForegroundColor White
    Write-Host "  -> Claude config: $claudeMd" -ForegroundColor White
}

if ($Integration -in @("Windsurf", "Both")) {
    Write-Host "  -> Windsurf skill: $windsurfSkills" -ForegroundColor White
    Write-Host "  -> Windsurf config: $windsurfAgents" -ForegroundColor White
}

if ($Integration -eq "Copilot") {
    Write-Host "  -> Copilot personal skill: $copilotSkills" -ForegroundColor White
    Write-Host "  -> Copilot global instructions: $copilotInstructions" -ForegroundColor White
}
if ($Integration -eq "Antigravity") {
    Write-Host "  -> Antigravity IDE/app skill: $antigravityAppSkills" -ForegroundColor White
    Write-Host "  -> Antigravity CLI skill: $antigravityCliSkills" -ForegroundColor White
    Write-Host "  -> Antigravity global instructions: $antigravityAgents" -ForegroundColor White
}
if ($Integration -eq "GeminiCLI") {
    Write-Host "  -> Gemini CLI skill: $geminiCliSkills" -ForegroundColor White
    Write-Host "  -> Gemini CLI global context: $geminiCliContext" -ForegroundColor White
}
if ($Integration -eq "Codex") {
    Write-Host "  -> Codex skill: $codexSkills" -ForegroundColor White
    Write-Host "  -> Codex global instructions: $codexAgents" -ForegroundColor White
}
if ($Integration -eq "Cursor") {
    Write-Host "  -> Cursor skill: $cursorSkills" -ForegroundColor White
}
if ($Integration -eq "Kiro") {
    Write-Host "  -> Kiro skill: $kiroSkills" -ForegroundColor White
    Write-Host "  -> Kiro global steering instructions: $kiroSteering" -ForegroundColor White
}

Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
if ($Integration -eq "Windsurf") {
    Write-Host "  1. Restart Windsurf to load the skill and Cascade hook" -ForegroundColor White
} elseif ($Integration -eq "Copilot") {
    Write-Host "  1. Start a new GitHub Copilot Agent chat in VS Code" -ForegroundColor White
} elseif ($Integration -eq "Antigravity") {
    Write-Host "  1. Restart Antigravity IDE/app or start a new Antigravity CLI session" -ForegroundColor White
} elseif ($Integration -eq "GeminiCLI") {
    Write-Host "  1. Start a new Gemini CLI session (user skill: ~/.gemini/skills/ai-cross-mem)" -ForegroundColor White
} elseif ($Integration -in @("Codex", "Cursor", "Kiro")) {
    Write-Host "  1. Start a new $Integration session to discover its global skill" -ForegroundColor White
} elseif ($Integration -eq "Both") {
    Write-Host "  1. Open a new Claude Code session and restart Windsurf" -ForegroundColor White
} else {
    Write-Host "  1. Open a new Claude Code session" -ForegroundColor White
}
Write-Host "  2. Try: 'remember this: I installed ai-cross-mem'" -ForegroundColor White
Write-Host "  3. In another session: 'what did we install recently?'" -ForegroundColor White
Write-Host ""
Write-Host "See README.md for more information and troubleshooting" -ForegroundColor Cyan
Write-Host ""
