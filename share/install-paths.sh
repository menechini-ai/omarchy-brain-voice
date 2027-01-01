# shellcheck shell=bash
# Sourced by install/uninstall before any destructive filesystem operation.
validate_install_prefix() {
  if [[ $EUID -eq 0 ]]; then
    echo 'Run this script as your desktop user, not as root.' >&2
    return 1
  fi
  local resolved home_resolved source_resolved
  resolved=$(realpath -m -- "$1")
  home_resolved=$(realpath -m -- "$HOME")
  source_resolved=$(realpath -m -- "$2")
  case "$resolved" in
    /|/usr|/usr/local|/home|/tmp|/var|/opt|"$home_resolved"|"$source_resolved")
      echo 'Refusing an unsafe install prefix.' >&2
      return 1 ;;
  esac
  if [[ -d $resolved ]] && [[ -n $(find "$resolved" -mindepth 1 -maxdepth 1 -print -quit) ]] \
     && [[ ! -f "$resolved/.omarchy-brain-voice-install" ]] \
     && [[ ! -f "$resolved/src/omarchy_brain_voice/__init__.py" || ! -f "$resolved/bin/omarchy-brain-voice" ]]; then
    echo 'Refusing to overwrite/remove a nonempty directory that is not an OMA installation.' >&2
    return 1
  fi
}

# Resolve [claude].vault from config.toml with ~ expanded. An explicit empty
# value means vault access is disabled; a missing/invalid file uses the default.
vault_path_from_config() {
  local config="${1:-$HOME/.config/omarchy-brain-voice/config.toml}"
  local default="${2:-$HOME/vault/secondbrain}"
  python3 - "$config" "$default" <<'PY'
import os, sys, tomllib
config, default = sys.argv[1], sys.argv[2]
try:
    with open(config, "rb") as stream:
        data = tomllib.load(stream)
except (OSError, ValueError):
    data = {}
section = data.get("claude")
raw = section.get("vault", default) if isinstance(section, dict) else default
if not isinstance(raw, str):
    raw = default
raw = raw.strip()
print(os.path.expanduser(raw) if raw else "")
PY
}
