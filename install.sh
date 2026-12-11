#!/bin/sh
set -eu

REPOSITORY="hugoafj/ai-cross-mem"
VERSION="${AI_CROSS_MEM_VERSION:-latest}"
integration=""

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || pwd)

# In a source checkout or an installed wheel, delegate to the bundled
# integration installer. With only this bootstrap script, install from a
# GitHub Release without cloning the repository.
if [ -f "$script_dir/install-integrations.sh" ] && [ -d "$script_dir/skills" ]; then
    integration="${1:-both}"
    exec bash "$script_dir/install-integrations.sh" "$integration"
fi

while [ "$#" -gt 0 ]; do
    case "$1" in
        --integration|-i)
            [ "$#" -ge 2 ] || fail "--integration requires an integration name."
            integration="$2"
            shift 2
            ;;
        --version)
            [ "$#" -ge 2 ] || fail "--version requires a version such as 1.2.3."
            VERSION="$2"
            shift 2
            ;;
        -h|--help)
            printf 'Usage: install.sh [--version VERSION] [--integration NAME]\n'
            printf 'Or set AI_CROSS_MEM_VERSION to pin a release.\n'
            exit 0
            ;;
        *)
            fail "Unknown bootstrap option: $1"
            ;;
    esac
done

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
pipx_bin=$(pipx environment --value PIPX_BIN_DIR 2>/dev/null || true)
if [ -n "$pipx_bin" ] && [ -x "$pipx_bin/ai-cross-mem" ]; then
    if [ -n "$integration" ]; then
        exec "$pipx_bin/ai-cross-mem" install --integration "$integration"
    fi
    exec "$pipx_bin/ai-cross-mem" install
fi
if command -v ai-cross-mem >/dev/null 2>&1; then
    if [ -n "$integration" ]; then
        exec ai-cross-mem install --integration "$integration"
    fi
    exec ai-cross-mem install
fi
printf 'Installed ai-cross-mem. Open a new terminal and run: ai-cross-mem install\n'
