#!/usr/bin/env bash
# omarchy-brain-voice installer. Safe to re-run; every step is idempotent.
set -euo pipefail

ASSUME_YES=0
usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Installs omarchy-brain-voice for the current desktop user. Safe to re-run.

Options:
  -y, --yes    answer yes to the optional installation steps
  -h, --help   show this help and exit
EOF
}

while (( $# > 0 )); do
  case "$1" in
    -y|--yes) ASSUME_YES=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

PREFIX="${PREFIX:-$HOME/.local/share/omarchy-brain-voice}"
BINDIR="${BINDIR:-$HOME/.local/bin}"
PLUGINDIR="$HOME/.config/omarchy/plugins"
CONFIGDIR="$HOME/.config/omarchy-brain-voice"
UNITDIR="$HOME/.config/systemd/user"
SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=share/install-paths.sh
source "$SOURCE/share/install-paths.sh"
validate_install_prefix "$PREFIX" "$SOURCE"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
step() { printf '\033[1;34m::\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*"; }
ask() {
  if (( ASSUME_YES )); then
    printf '   %s [y/N] y (--yes)\n' "$1"
    return 0
  fi
  local reply=""
  read -rp "   $1 [y/N] " reply || return 1
  [[ "$reply" =~ ^[Yy] ]]
}

# Install one package, checking pacman's sync databases first. A fresh or
# long-idle machine can have no databases at all, and then `pacman -S` fails
# with "database file for 'extra' does not exist". Never fatal: a missing
# optional package must not abandon a half-finished install.
pacman_install() {
  local pkg="$1"
  if ! compgen -G "/var/lib/pacman/sync/*.db" >/dev/null 2>&1 \
     || ! pacman -Sp "$pkg" >/dev/null 2>&1; then
    warn "pacman's sync databases are missing or too stale to find $pkg."
    if ask "refresh them with 'sudo pacman -Sy'?"; then
      sudo pacman -Sy || { warn "could not refresh the databases"; return 1; }
    else
      return 1
    fi
  fi
  sudo pacman -S --needed --noconfirm "$pkg"
}

bold "omarchy-brain-voice installer"
echo "Voice control for Omarchy with the Claude engine."
echo

# --- sanity ----------------------------------------------------------------
if ! command -v hyprctl >/dev/null; then
  warn "hyprctl not found — this add-on drives Hyprland and needs it."
  exit 1
fi
if ! command -v python3 >/dev/null; then
  warn "python3 not found — omarchy-brain-voice needs Python 3.11 or newer."
  exit 1
fi
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  warn "Python 3.11 or newer is required (found $(python3 --version 2>&1))."
  exit 1
fi
if ! command -v omarchy >/dev/null; then
  warn "the omarchy CLI was not found. Things will mostly work, but the"
  warn "assistant loses half of what it can do."
fi

# --- files -----------------------------------------------------------------
step "installing to $PREFIX"
mkdir -p "$PREFIX" "$BINDIR" "$CONFIGDIR"
rm -rf "${PREFIX:?}/src" "${PREFIX:?}/bin" "${PREFIX:?}/share" "${PREFIX:?}/omarchy" "${PREFIX:?}/.venv"
cp -R "$SOURCE/src" "$SOURCE/bin" "$SOURCE/share" "$SOURCE/omarchy" "$PREFIX/"
touch "$PREFIX/.omarchy-brain-voice-install"
chmod +x "$PREFIX/bin/omarchy-brain-voice"
ln -sf "$PREFIX/bin/omarchy-brain-voice" "$BINDIR/omarchy-brain-voice"
echo "   omarchy-brain-voice -> $BINDIR/omarchy-brain-voice"

if [[ ! -f "$CONFIGDIR/config.toml" ]]; then
  cp "$SOURCE/share/config.example.toml" "$CONFIGDIR/config.toml"
  echo "   wrote $CONFIGDIR/config.toml"
else
  echo "   kept your existing $CONFIGDIR/config.toml"
fi

# Empty env file, mode 600. Never copy a key out of the current shell.
ENVFILE="$CONFIGDIR/env"
if [[ ! -f "$ENVFILE" ]]; then
  umask 077
  cat > "$ENVFILE" <<'EOF'
# Keys for the systemd user service and for `omarchy-brain-voice` run from a
# terminal. chmod 600. A key exported in your shell does not reach systemd.
# Only the optional `responses` task provider reads a key from here (OPENAI_API_KEY).
# The Claude voice engine needs no key.
EOF
  chmod 600 "$ENVFILE"
  echo "   wrote $ENVFILE (mode 600)"
else
  chmod 600 "$ENVFILE" 2>/dev/null || true
  echo "   kept your existing $ENVFILE"
fi

case ":$PATH:" in
  *":$BINDIR:"*) ;;
  *) warn "$BINDIR is not on your PATH — add it, or the keybindings will not work." ;;
esac

# --- voices and models -----------------------------------------------------
echo
step "voices and models"
VOICES_READY=1
for item in edge-venv/bin/python tts-venv/bin/python \
            kokoro/kokoro-v1.0.onnx kokoro/voices-v1.0.bin vad/silero_vad.onnx; do
  [[ -e "$PREFIX/$item" ]] || VOICES_READY=0
done
if (( VOICES_READY )); then
  echo "   already present in $PREFIX"
elif [[ ! -f "$SOURCE/tools/bootstrap-claude-engine.sh" ]]; then
  warn "bootstrap script not found; voices and models were not set up"
elif ask "set up voices, models and note templates now (about 400 MB download)?"; then
  PERSONAL_ARGS=()
  [[ -d "$SOURCE/second-brain-kit" ]] && PERSONAL_ARGS=(--personal "$SOURCE/second-brain-kit")
  if ! bash "$SOURCE/tools/bootstrap-claude-engine.sh" --prefix "$PREFIX" "${PERSONAL_ARGS[@]}"; then
    warn "voice setup did not finish; re-run it later with:"
    echo "     tools/bootstrap-claude-engine.sh --personal second-brain-kit"
  fi
else
  warn "skipped — the voice stays silent until you run:"
  echo "     tools/bootstrap-claude-engine.sh --personal second-brain-kit"
fi

# --- engine ----------------------------------------------------------------
# The Claude engine is the only voice engine; it needs no API key.
echo
step "Engine"
echo "   engine = claude: no API key needed"
# Skills do cofre para o agente de voz: um plugin só com links para ~/.claude/skills (uma fonte só).
SKILLS_PLUGIN="$PREFIX/skills-plugin"
mkdir -p "$SKILLS_PLUGIN/.claude-plugin" "$SKILLS_PLUGIN/skills"
printf '%s\n' '{"name": "brain-skills", "version": "1.0.0", "description": "Brain skills for the voice agent"}' \
  > "$SKILLS_PLUGIN/.claude-plugin/plugin.json"
# A lista vem de [claude].skills no config.toml; sem a chave, valem as skills padrão do cofre.
SKILLS_LIST=$(python3 - "$CONFIGDIR/config.toml" <<'PY' 2>/dev/null || true
import sys, tomllib
try:
    cfg = tomllib.load(open(sys.argv[1], "rb"))
except (OSError, ValueError):
    cfg = {}
print(*cfg.get("claude", {}).get("skills", ["study-brain", "project-brain", "idea-brain", "article-brain", "form-brain", "cli-for-agents", "verify-with-evidence", "rigorous-review", "agent-compatibility", "state-machine"]))
PY
)
[[ -n "$SKILLS_LIST" ]] || SKILLS_LIST="study-brain project-brain idea-brain article-brain form-brain cli-for-agents verify-with-evidence rigorous-review agent-compatibility state-machine"
for skill in $SKILLS_LIST; do
  if [[ -f "$HOME/.claude/skills/$skill/SKILL.md" ]]; then
    ln -sfn "$HOME/.claude/skills/$skill" "$SKILLS_PLUGIN/skills/$skill"
  else
    warn "skill $skill not found in ~/.claude/skills (the voice agent will not have it)"
  fi
done
echo "   vault skills for the voice agent: $SKILLS_PLUGIN"

# --- clicks and scrolling --------------------------------------------------
# Hyprland has no click dispatcher: click_text and wheel scrolling go through
# ydotool. Optional — without it typing and shortcuts still work, but pressing
# a button or focusing a field needs the pointer to click.
echo
step "clicks (ydotool)"
if command -v ydotool >/dev/null 2>&1 && systemctl --user is-active --quiet ydotool.service 2>/dev/null; then
  echo "   ydotool already installed and running"
elif ask "install ydotool so the assistant can click and scroll? (pacman + input group)"; then
  if ! command -v ydotool >/dev/null 2>&1; then
    pacman_install ydotool || warn "ydotool was not installed; clicks stay unavailable"
  fi
  if command -v ydotool >/dev/null 2>&1; then
    if ! id -nG | tr ' ' '\n' | grep -Fx input >/dev/null; then
      echo "   adding $USER to the input group (needed to reach /dev/uinput)"
      sudo usermod -aG input "$USER" || warn "could not add $USER to the input group; run: sudo usermod -aG input $USER"
    fi
    # Reload the udev rule installed by the package so /dev/uinput is group
    # input without waiting for a reboot. Non-fatal: a re-login fixes it too.
    sudo udevadm control --reload-rules 2>/dev/null || true
    sudo udevadm trigger --action=add --name-match=/dev/uinput 2>/dev/null || true
    systemctl --user enable ydotool.service >/dev/null 2>&1 \
      || warn "could not enable ydotool.service"
    if systemctl --user start ydotool.service 2>/dev/null; then
      echo "   ydotool.service is running"
    else
      warn "ydotool.service did not start yet (the input group only applies to a new login):"
      echo "     log out and back in, then run: systemctl --user start ydotool"
    fi
  fi
else
  warn "skipped — clicks and scrolling stay unavailable until you run:"
  echo "     sudo pacman -S ydotool && sudo usermod -aG input \$USER"
  echo "     # log out and back in, then: systemctl --user enable --now ydotool"
fi

# --- desktop integration ---------------------------------------------------
echo
step "desktop integration"
if [[ -d "$HOME/.config/omarchy" ]] && ask "install the bar widget plugin?"; then
  mkdir -p "$PLUGINDIR"
  rm -rf "${PLUGINDIR:?}/voice.indicator"
  cp -R "$SOURCE/plugin/voice.indicator" "$PLUGINDIR/"
  echo "   installed to $PLUGINDIR"
  if command -v omarchy >/dev/null && omarchy bar put voice.indicator --section right >/dev/null 2>&1; then
    echo "   placed on the bar, right section"
  else
    warn "could not place it automatically. Add it with:"
    echo "     omarchy bar put voice.indicator --section right"
  fi
fi

# Panels: orb (listening glow), transcript card (with the Responder button) and the
# settings card (SUPER + ALT + V). They only load after the shell restarts.
if [[ -d "$HOME/.config/omarchy" ]] && ask "install the orb, transcript and settings panels?"; then
  mkdir -p "$PLUGINDIR"
  for panel in voice.orb voice.transcript voice.settings; do
    rm -rf "${PLUGINDIR:?}/$panel"
    cp -R "$SOURCE/plugin/$panel" "$PLUGINDIR/"
    if command -v omarchy >/dev/null && omarchy plugin enable "$panel" >/dev/null 2>&1; then
      echo "   $panel installed and enabled"
    else
      warn "$panel copied, but could not be enabled automatically. Run: omarchy plugin enable $panel"
    fi
  done
  echo "   restart the shell to load them: omarchy-restart-shell"
fi

# Note templates for the meeting and interview modes (the vault template is the one format definition).
VAULT="$(vault_path_from_config "$CONFIGDIR/config.toml")"
if [[ -z "$VAULT" ]]; then
  echo "   note templates skipped: vault access is disabled in config.toml"
elif [[ -d "$VAULT" ]]; then
  mkdir -p "$VAULT/_templates"
  for tpl in meeting.md interview.md; do
    if [[ ! -e "$VAULT/_templates/$tpl" ]]; then
      cp "$SOURCE/second-brain-kit/vault-templates/$tpl" "$VAULT/_templates/$tpl"
      echo "   vault template added: _templates/$tpl"
    fi
  done
else
  warn "vault not found at $VAULT; note templates not installed (set [claude].vault in config.toml)"
fi

# The `omarchy brain-voice ...` routes. Optional and off by default: they need a
# directory that `omarchy` itself scans, which is the one holding the omarchy
# binary — /usr/bin, and therefore root. Without this you still have the
# `omarchy-brain-voice` command; you just do not get the omarchy-native spelling.
OMARCHY_BIN=$(dirname "$(command -v omarchy 2>/dev/null || echo /usr/bin/omarchy)")
if [[ -d $OMARCHY_BIN ]] && ask "also install the 'omarchy brain-voice ...' commands into $OMARCHY_BIN (needs sudo)?"; then
  if sudo install -m 755 "$SOURCE"/omarchy/bin/omarchy-brain-voice* "$OMARCHY_BIN/"; then
    echo "   installed. Try: omarchy brain-voice doctor"
  else
    warn "could not install them; 'omarchy-brain-voice' still works on its own."
  fi
fi

if ask "install the systemd user service (starts with your session)?"; then
  mkdir -p "$UNITDIR"
  cp "$SOURCE/share/omarchy-brain-voice.service" "$UNITDIR/"
  systemctl --user daemon-reload
  systemctl --user enable omarchy-brain-voice.service
  echo "   enabled. Start it now with: systemctl --user start omarchy-brain-voice"
  if systemctl --user is-active --quiet omarchy-brain-voice.service 2>/dev/null; then
    if systemctl --user restart omarchy-brain-voice.service; then
      echo "   restarted the running service with the new files"
    else
      warn "could not restart the running service; run: systemctl --user restart omarchy-brain-voice"
    fi
  fi
fi

# --- keybindings -----------------------------------------------------------
echo
step "keybindings"
BINDINGS="$HOME/.config/hypr/bindings.lua"
if [[ ! -f "$BINDINGS" ]]; then
  warn "$BINDINGS does not exist. Add this by hand:"
  sed 's/^/     /' "$SOURCE/share/bindings.lua.snippet"
elif grep -q 'omarchy-brain-voice' "$BINDINGS"; then
  echo "   already bound in $BINDINGS"
  if ! grep -q 'listen answer' "$BINDINGS" && ask "also bind SUPER + ALT + V (settings) and SUPER + ALT + R (answer)?"; then
    cp "$BINDINGS" "$BINDINGS.bak-voice"
    cat >> "$BINDINGS" <<'LUA'

-- omarchy-brain-voice -------------------------------------------------------------
-- Settings card and the Responder button (meeting/interview modes).
if o.cmd_present("omarchy-brain-voice") then
  o.bind("SUPER + ALT + V", "Voice settings", "omarchy-brain-voice settings")
  o.bind("SUPER + ALT + R", "Voice: answer the last heard question", "omarchy-brain-voice listen answer")
end
LUA
    hyprctl reload >/dev/null 2>&1 || warn "could not reload Hyprland; the bindings apply on next reload"
  fi
elif ask "bind SUPER + SHIFT + V in $BINDINGS?"; then
  cp "$BINDINGS" "$BINDINGS.bak-voice"
  cat >> "$BINDINGS" <<'LUA'

-- omarchy-brain-voice ------------------------------------------------------------
-- Avoids SUPER + V (Universal paste) and SUPER + CTRL + V (clipboard manager).
-- Listening is off until this key turns it on, and off again when it does.
if o.cmd_present("omarchy-brain-voice") then
  o.bind("SUPER + SHIFT + V", "Toggle voice control", "omarchy-brain-voice listen toggle")
  o.bind("SUPER + ALT + V", "Voice settings", "omarchy-brain-voice settings")
  o.bind("SUPER + ALT + R", "Voice: answer the last heard question", "omarchy-brain-voice listen answer")
end
LUA
  echo "   appended, backup at $BINDINGS.bak-voice"
  if hyprctl reload >/dev/null 2>&1; then
    echo "   reloaded — SUPER + SHIFT + V is live"
  else
    warn "could not reload Hyprland; the binding applies on next reload"
  fi
else
  echo "   skipped. The snippet is at $SOURCE/share/bindings.lua.snippet"
fi

echo
bold "next"
echo "   omarchy-brain-voice doctor              check every moving part"
echo "   omarchy-brain-voice --dry-run say \"...\"  try a command without a microphone"
echo "   systemctl --user start omarchy-brain-voice"
