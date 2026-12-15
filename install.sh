#!/bin/sh
set -eu

REPOSITORY="hugoafj/ai-cross-mem"
VERSION="${AI_CROSS_MEM_VERSION:-latest}"
version_requested="${AI_CROSS_MEM_VERSION:-}"
integration=""

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || pwd)

while [ "$#" -gt 0 ]; do
    case "$1" in
        --integration|-i)
            [ "$#" -ge 2 ] || fail "--integration requires an integration name."
            [ -n "$2" ] || fail "--integration requires an integration name."
            integration="$2"
            shift 2
            ;;
        --version)
            [ "$#" -ge 2 ] || fail "--version requires a version such as 1.2.3."
            [ -n "$2" ] || fail "--version requires a version such as 1.2.3."
            VERSION="$2"
            version_requested="$2"
            shift 2
            ;;
        -h|--help)
            printf 'Usage: install.sh [--version VERSION] [--integration NAME]\n'
            printf 'Without --integration, installs only the CLI. Run ai-cm to configure integrations.\n'
            printf 'Or set AI_CROSS_MEM_VERSION to pin a release.\n'
            exit 0
            ;;
        *)
            if [ "$#" -eq 1 ] && [ -z "$integration" ] && [ "${1#-}" = "$1" ]; then
                integration="$1"
                shift
            else
                fail "Unknown bootstrap option: $1"
            fi
            ;;
    esac
done

case "$integration" in
    ""|claude|windsurf|opencode|copilot|antigravity|gemini-cli|codex|cursor|kiro) ;;
    *) fail "Unknown integration: $integration" ;;
esac
if [ -n "$integration" ] && [ -z "$version_requested" ] &&
    [ -f "$script_dir/install-integrations.sh" ] &&
    [ -d "$script_dir/skills" ]; then
    exec bash "$script_dir/install-integrations.sh" "$integration"
fi

case "$VERSION" in
    latest) release_api="https://api.github.com/repos/$REPOSITORY/releases/latest" ;;
    *)
        printf '%s' "$VERSION" | grep -Eq '^v?[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$' ||
            fail "Invalid release version: $VERSION"
        release_api="https://api.github.com/repos/$REPOSITORY/releases/tags/$VERSION"
        ;;
esac

command -v curl >/dev/null 2>&1 || fail "curl is required."
command -v python3 >/dev/null 2>&1 || fail "Python 3 is required to verify release metadata and checksums."
command -v pipx >/dev/null 2>&1 || fail "pipx is required. Install it from https://pipx.pypa.io/ and retry."

release_json=$(curl -fsSL "$release_api") || fail "Could not fetch GitHub release metadata."
asset_urls=$(printf '%s' "$release_json" | python3 -c '
import json
import sys

release = json.load(sys.stdin)
assets = release.get("assets", [])
wheels = [item for item in assets if item.get("name", "").startswith("ai_cross_mem-") and item.get("name", "").endswith(".whl")]
checksums = [item for item in assets if item.get("name") == "checksums.txt"]
if len(wheels) != 1 or len(checksums) != 1:
    raise SystemExit("Release must contain exactly one ai_cross_mem wheel and checksums.txt.")
tag = release.get("tag_name", "")
tag_version = tag[1:] if tag.startswith("v") else tag
wheel_parts = wheels[0]["name"].split("-")
if not tag_version or len(wheel_parts) < 4 or wheel_parts[1] != tag_version:
    raise SystemExit("The release tag and wheel version do not match.")
print(tag + "\t" + wheels[0]["name"] + "\t" + wheels[0]["browser_download_url"] + "\t" + checksums[0]["browser_download_url"])
') || fail "The release does not contain the expected wheel and checksums."

release_tag=$(printf '%s' "$asset_urls" | cut -f1)
wheel_name=$(printf '%s' "$asset_urls" | cut -f2)
wheel_url=$(printf '%s' "$asset_urls" | cut -f3)
checksums_url=$(printf '%s' "$asset_urls" | cut -f4)
temporary_dir=$(mktemp -d "${TMPDIR:-/tmp}/ai-cross-mem-install.XXXXXX") ||
    fail "Could not create a temporary download directory."
trap 'rm -rf "$temporary_dir"' EXIT HUP INT TERM
wheel_path="$temporary_dir/$wheel_name"
checksums_path="$temporary_dir/checksums.txt"

curl -fsSL "$wheel_url" -o "$wheel_path" || fail "Could not download the release wheel."
curl -fsSL "$checksums_url" -o "$checksums_path" || fail "Could not download checksums.txt."
python3 - "$checksums_path" "$wheel_path" "$wheel_name" <<'PY'
import hashlib
import sys
from pathlib import Path

checksum_file, wheel_file, wheel_name = map(str, sys.argv[1:])
expected = None
for line in Path(checksum_file).read_text(encoding="utf-8").splitlines():
    fields = line.split()
    if len(fields) >= 2 and fields[-1].lstrip("*") == wheel_name:
        expected = fields[0].lower()
        break
if not expected or len(expected) != 64:
    raise SystemExit("No valid SHA256 checksum was found for the release wheel.")
digest = hashlib.sha256(Path(wheel_file).read_bytes()).hexdigest()
if digest != expected:
    raise SystemExit("SHA256 verification failed; refusing to install the wheel.")
PY

printf 'Latest release %s detected; installing its verified wheel.\n' "$release_tag"
pipx install --force "$wheel_path" || fail "pipx could not install ai-cross-mem."
if [ -n "$integration" ]; then
    pipx_bin=$(pipx environment --value PIPX_BIN_DIR 2>/dev/null || true)
    if [ -n "$pipx_bin" ] && [ -x "$pipx_bin/ai-cross-mem" ]; then
        "$pipx_bin/ai-cross-mem" install --integration "$integration"
    elif command -v ai-cross-mem >/dev/null 2>&1; then
        ai-cross-mem install --integration "$integration"
    else
        fail "CLI installed, but could not install $integration. Open a new terminal and run ai-cm."
    fi
else
    cat <<'EOF'
Installed ai-cross-mem. No IDE or CLI integrations were installed.

Next steps:
  1. Run ai-cm to open the TUI and manage integrations, search memories, or check for updates.
     If the command is not found, run pipx ensurepath and reopen your terminal.
  2. Open IDEs / CLIs, select your tools, choose Save changes, and exit the TUI.
  3. Start a new session in an IDE or CLI you integrated.
  4. Your assistant can save and recall shared memories during chat.
  5. To save a memory explicitly, ask: "Make sure to store this decision in memory."
  6. In a new session, ask: "Why did we decide to implement rate limiting that way?"
EOF
fi
