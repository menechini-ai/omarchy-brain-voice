#!/usr/bin/env bash
# Prepara um notebook novo para o Omarchy Brain Voice com o motor `claude`.
# Cria vozes e modelos (com conferência de sha256), configuração inicial e, se
# pedido, skills e CLAUDE.md pessoais. O install.sh chama este script quando as
# vozes ainda faltam. Não sobrescreve nada que já exista. Depois, rode ./install.sh.
# Uso: tools/bootstrap-claude-engine.sh [--dry-run] [--prefix DIR] [--personal DIR]
#                                      [--skip-venvs] [--skip-models]
# Documento completo: docs/claude-engine-setup.md
set -euo pipefail

PREFIX="${HOME}/.local/share/omarchy-brain-voice"
CONFIGDIR="${HOME}/.config/omarchy-brain-voice"
CLAUDEDIR="${HOME}/.claude"
SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRY=0
PERSONAL=""
SKIP_VENVS=0
SKIP_MODELS=0

while (( $# > 0 )); do
  case "$1" in
    --dry-run) DRY=1; shift ;;
    --prefix) PREFIX="${2:?--prefix pede um diretório}"; shift 2 ;;
    --personal) PERSONAL="${2:?--personal pede um diretório}"; shift 2 ;;
    --skip-venvs) SKIP_VENVS=1; shift ;;
    --skip-models) SKIP_MODELS=1; shift ;;
    -h|--help) sed -n '2,8p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "opção desconhecida: $1" >&2; exit 1 ;;
  esac
done

source "$SOURCE/share/install-paths.sh"

step() { printf '\033[1;34m::\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*"; }
ok()   { printf '   %s\n' "$*"; }
# Em --dry-run só mostra o que faria.
run() { if (( DRY )); then printf '   [dry-run] %s\n' "$*"; else "$@"; fi; }

# Versões e somas conferidas em 2026-12-10 (ver docs/claude-engine-setup.md).
EDGE_PKGS=(edge-tts==7.4.2)
TTS_PKGS=(kokoro-onnx==0.4.7 onnxruntime==1.32.0 numpy==2.5.5 soundfile==0.14.0
          espeakng-loader==0.2.4 phonemizer-fork==3.3.1)
# destino relativo ao PREFIX | sha256 (vazio = só baixa) | url
MODELS=(
  "kokoro/kokoro-v1.0.onnx|7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5|https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
  "kokoro/voices-v1.0.bin|bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d|https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
  "vad/silero_vad.onnx|f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31|https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx"
  "piper/pt_BR-faber-medium.onnx|75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc|https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx"
  "piper/pt_BR-faber-medium.onnx.json||https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json"
)

step "requisitos"
missing=0
for cmd in python3 git curl sha256sum; do
  command -v "$cmd" >/dev/null || { warn "falta: $cmd"; missing=1; }
done
command -v claude >/dev/null || warn "o Claude Code (comando 'claude') não está instalado; instale e entre com o login do plano"
command -v hyprctl >/dev/null || warn "hyprctl não encontrado: o Omarchy Brain Voice precisa do Hyprland"
command -v superwhisper >/dev/null || warn "superwhisper não encontrado: instale o pacote superwhisper-bin e configure o modo Offline"
(( missing == 0 )) || { warn "instale o que falta e rode de novo"; exit 1; }
ok "python $(python3 --version | cut -d' ' -f2), prefixo: $PREFIX"
(( DRY )) && ok "modo --dry-run: nada será criado"

# --- ambientes de voz ------------------------------------------------------
venv_has_pkgs() {  # dir pacote...
  local dir="$1"; shift
  [[ -x "$dir/bin/python" ]] || return 1
  local pkg
  for pkg in "$@"; do
    "$dir/bin/python" -m pip show "${pkg%%==*}" >/dev/null 2>&1 || return 1
  done
}

make_venv() {  # nome pacotes...
  local name="$1"; shift
  local dir="$PREFIX/$name"
  if venv_has_pkgs "$dir" "$@"; then ok "$name já existe, mantido"; return; fi
  if [[ -e "$dir" ]]; then
    warn "$name incompleto; recriando"
    run rm -rf "$dir"
  fi
  run python3 -m venv "$dir"
  run "$dir/bin/pip" install --quiet "$@"
  if (( ! DRY )) && ! venv_has_pkgs "$dir" "$@"; then
    warn "$name: instalação dos pacotes falhou; removendo o ambiente incompleto"
    rm -rf "$dir"
    return 1
  fi
}

if (( SKIP_VENVS )); then
  step "ambientes de voz: pulado (--skip-venvs)"
else
  step "ambientes de voz (Edge e Kokoro)"
  run mkdir -p "$PREFIX"
  make_venv edge-venv "${EDGE_PKGS[@]}"
  make_venv tts-venv "${TTS_PKGS[@]}"
fi

# --- modelos ---------------------------------------------------------------
sha_of() { sha256sum "$1" | cut -d' ' -f1; }

fetch_model() {  # "destino|sha|url"
  local rel sum url dest part
  IFS='|' read -r rel sum url <<<"$1"
  dest="$PREFIX/$rel"
  if [[ -f "$dest" ]]; then
    if [[ -z "$sum" || "$(sha_of "$dest")" == "$sum" ]]; then ok "$rel já existe, mantido"; return; fi
    warn "$rel existe mas a soma não bate; não vou sobrescrever. Confira o arquivo."
    return
  fi
  run mkdir -p "$(dirname "$dest")"
  part="$dest.part"
  ok "baixando $rel"
  run curl -fsSL --retry 3 -o "$part" "$url"
  (( DRY )) && return
  if [[ -n "$sum" && "$(sha_of "$part")" != "$sum" ]]; then
    mv "$part" "$dest.bad"
    warn "$rel: a soma sha256 NÃO bate (o arquivo mudou na origem?). Guardei como $rel.bad; confira antes de usar."
    return
  fi
  mv "$part" "$dest"
  ok "$rel baixado e conferido"
}

if (( SKIP_MODELS )); then
  step "modelos: pulado (--skip-models)"
else
  step "modelos de voz (cerca de 400 MB)"
  for entry in "${MODELS[@]}"; do fetch_model "$entry"; done
fi

# --- configuração ----------------------------------------------------------
step "configuração"
if [[ -f "$CONFIGDIR/config.toml" ]]; then
  ok "$CONFIGDIR/config.toml já existe, mantido"
else
  run mkdir -p "$CONFIGDIR"
  run cp "$SOURCE/share/config.example.toml" "$CONFIGDIR/config.toml"
  ok "criado a partir de share/config.example.toml (engine = \"claude\"); revise a seção [claude]"
fi

# --- skills e CLAUDE.md pessoais ------------------------------------------
if [[ -n "$PERSONAL" ]]; then
  step "skills e regras pessoais (de $PERSONAL)"
  run mkdir -p "$CLAUDEDIR/skills"
  if [[ -d "$PERSONAL/skills" ]]; then
    for skill in "$PERSONAL"/skills/*/; do
      name="$(basename "$skill")"
      if [[ -e "$CLAUDEDIR/skills/$name" ]]; then ok "skill $name já existe, mantida"
      else run cp -r "${skill%/}" "$CLAUDEDIR/skills/$name"; ok "skill $name copiada"; fi
    done
  else
    warn "sem pasta skills/ em $PERSONAL"
  fi
  if [[ -d "$PERSONAL/vault-templates" ]]; then
    VAULT="$(vault_path_from_config "$CONFIGDIR/config.toml")"
    if [[ -z "$VAULT" ]]; then
      ok "vault desativado no config.toml; modelos do cofre não copiados"
    elif [[ -d "$VAULT" ]]; then
      run mkdir -p "$VAULT/_templates"
      for f in "$PERSONAL"/vault-templates/*.md; do
        [[ -e "$f" ]] || continue
        [[ -e "$VAULT/_templates/$(basename "$f")" ]] && continue
        run cp "$f" "$VAULT/_templates/"; ok "modelo $(basename "$f") copiado"
      done
    else
      warn "cofre não encontrado em $VAULT; ajuste [claude].vault ou crie o cofre e rode de novo"
    fi
  fi
  if [[ ! -f "$PERSONAL/CLAUDE.md" && -f "$PERSONAL/CLAUDE.example.md" ]]; then
    warn "kit público: copie $PERSONAL/CLAUDE.example.md para ~/.claude/CLAUDE.md e troque <SEU_NOME>"
  fi
  if [[ -f "$PERSONAL/CLAUDE.md" ]]; then
    if [[ -e "$CLAUDEDIR/CLAUDE.md" ]]; then
      warn "$CLAUDEDIR/CLAUDE.md já existe e não foi tocado; compare com $PERSONAL/CLAUDE.md"
    else
      run cp "$PERSONAL/CLAUDE.md" "$CLAUDEDIR/CLAUDE.md"; ok "CLAUDE.md copiado"
    fi
  fi
else
  step "skills e regras pessoais: pulado (use --personal DIR para instalar)"
fi

echo
step "próximos passos (manuais)"
cat <<EOF
   1. Restaure o cofre (~/vault/secondbrain) e instale o ai-memory; a voz usa memory = true.
   2. Entre no Claude Code com o login do plano (nunca com chave de API paga).
   3. Rode: ./install.sh    (ele oferece criar vozes/modelos se faltarem; responda y ao serviço e ao atalho; n aos extras)
   4. systemctl --user start omarchy-brain-voice
   5. omarchy-brain-voice doctor
   6. omarchy-brain-voice listen say "pesquisa o que é Cilium em duas frases"
      (nenhuma janela de navegador deve abrir)
EOF
