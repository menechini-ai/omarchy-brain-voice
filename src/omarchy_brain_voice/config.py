"""Configuration loading.

Config lives at ~/.config/omarchy-brain-voice/config.toml. Every key has a working
default, so the file is optional.
"""

from __future__ import annotations

import os
import stat
import sys
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path

CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
CACHE_HOME = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
STATE_HOME = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
ENV_FILE = CONFIG_HOME / "omarchy-brain-voice" / "env"
SAFETY_ID_FILE = CONFIG_HOME / "omarchy-brain-voice" / "safety-id"


def _runtime_dir() -> Path:
    # Prefer the systemd runtime dir (mode 700). Never fall back to a world-
    # writable /tmp — the control socket would be an unauthenticated desktop
    # remote for every local user.
    xdg = os.environ.get("XDG_RUNTIME_DIR")
    if xdg:
        return Path(xdg) / "omarchy-brain-voice"
    return STATE_HOME / "omarchy-brain-voice" / "run"


RUNTIME_DIR = _runtime_dir()


def load_env_file(path: Path = ENV_FILE) -> list[str]:
    """Merge ~/.config/omarchy-brain-voice/env into os.environ.

    The systemd unit reads this file through EnvironmentFile, so the daemon has
    the keys either way. Without this, the *CLI* does not. A real environment
    variable always wins. Returns warnings (world-readable file, etc.).
    """
    warnings: list[str] = []
    try:
        st = path.stat()
        text = path.read_text()
    except OSError:
        return warnings
    if st.st_mode & 0o077:
        warnings.append(f"{path} is readable by group/other — chmod 600")
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip().strip('"').strip("'")
        if name and name not in os.environ:
            os.environ[name] = value
    return warnings


CONFIG_DIR = CONFIG_HOME / "omarchy-brain-voice"
CONFIG_FILE = CONFIG_DIR / "config.toml"
CACHE_DIR = CACHE_HOME / "omarchy-brain-voice"
STATE_DIR = STATE_HOME / "omarchy-brain-voice"
SOCKET_PATH = RUNTIME_DIR / "control.sock"
STATE_FILE = RUNTIME_DIR / "state.json"
# Its own file, deliberately. This changes ten times a second while listening;
# status changes a few times a minute. A watcher on the status file should not
# have to wake for every audio frame.
LEVEL_FILE = RUNTIME_DIR / "level"
LOG_FILE = STATE_DIR / "session.log"

# Actions matched by these patterns always ask before running. They are the
# things you cannot undo by saying "no, the other one".
DEFAULT_CONFIRM = [
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bpoweroff\b",
    r"\bsuspend\b",
    r"\bhibernat",
    r"\bomarchy\s+update\b",
    r"\bomarchy\s+drive\b",
    r"\bomarchy\s+pkg\b",
    r"\bomarchy\s+install\b",
    r"\bomarchy\s+refresh\b",
    r"\bomarchy\s+reinstall\b",
    r"\bhl\.dsp\.exit\b",
    r"\bclose[-_ ]?all\b",
]

# Never run, whatever the model decides. A voice channel is an open microphone;
# anything on this list is not worth the tail risk of a misheard sentence.
DEFAULT_DENY = [
    r"\brm\s+-[a-zA-Z]*[rf]",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r"\b(shred|wipefs)\b",
    r">\s*/dev/[sn][dv]",
    r"\bpasswd\b",
    r"\bsudo\b",
    r"\bpkexec\b",
    r"\bcryptsetup\b",
    r"\bcurl\b.*\|\s*(ba)?sh",
    r"\bgit\s+push\b",
    r"\bssh\b",
    # Apagar: qualquer rm/unlink (não só rm -rf), find -delete.
    r"\brm\b",
    r"\bunlink\b",
    r"\bfind\b.*-delete\b",
    # Segredos: arquivos .env, pastas e arquivos de segredo, chaves, credenciais, tokens.
    r"(^|[\s/'\"=~])\.env(\.[\w-]+)?($|[\s/'\"])",
    r"\bsecrets?\b",
    r"\.(pem|p12|pfx|key|kdbx)\b",
    r"\bid_(rsa|ed25519|ecdsa|dsa)\b",
    r"\.(ssh|gnupg|aws|netrc|npmrc|pypirc)\b",
    r"\bcredentials?\b",
    r"\bauth-tokens?\b",
    r"\b(printenv|api[_-]?key|access[_-]?token)\b",
]


# Keys that used to mean something. Kept out of `unknown_keys` so an existing
# config does not get reported as full of typos, and named in `doctor` so the
# user learns why the setting stopped having an effect rather than wondering.
RETIRED_KEYS = {
    "mode": "listening is toggle-only now; there is no always-on mode",
}


# Sections whose keys are namespaced rather than flattened, because the plain
# names are already taken by another section.
PREFIXED_SECTIONS = {"realtime", "live", "tasks", "network", "claude"}

# List-valued policy keys union with the built-in lists unless the matching
# `*_replace` flag is set. Unknown keys are kept so doctor can report typos.
LIST_UNION_KEYS = {
    "confirm_patterns": DEFAULT_CONFIRM,
    "deny_patterns": DEFAULT_DENY,
}


@dataclass
class Config:
    # --- openai ------------------------------------------------------------
    planner_model: str = "gpt-4.1"
    api_key_env: str = "OPENAI_API_KEY"
    # Tool rounds allowed on one spoken instruction before the assistant has to
    # be asked again. A goal worked properly is a loop — act, wait, look, act —
    # so 8 ran out halfway through anything with three steps in it and the user
    # had to say "carry on". Each round costs a turn against the per-minute
    # token budget, which is why this is 12 and not 30.
    max_turns: int = 12
    # Keep Realtime available while the Live transport is evaluated.
    engine: str = "realtime"  # realtime | live | claude

    # --- claude engine ------------------------------------------------------
    # Voz local (Superwhisper -> Claude -> Kokoro), sem a API de áudio da OpenAI.
    # provider "claude-code" usa o login do Claude Code (assinatura, sem chave);
    # provider "api" usa a API da Anthropic com ANTHROPIC_API_KEY (BLOQUEADO no código: cobrada por token).
    claude_provider: str = "claude-code"  # claude-code | api
    claude_model: str = "claude-haiku-5-5"
    claude_api_key_env: str = "ANTHROPIC_API_KEY"
    claude_max_tokens: int = 1024
    claude_history_messages: int = 24      # só provider api
    claude_timeout_seconds: float = 300.0  # notas de estudo longas levam mais tempo
    claude_voice: str = "pf_dora"          # Kokoro: pf_dora | pm_alex | pm_santa
    claude_speed: float = 1.0              # vale para Kokoro e Edge (1.1 = 10% mais rápido)
    claude_speak_max_chars: int = 3000     # fala corta a resposta neste tamanho (0 = sem limite); aula tem respostas longas
    claude_tts: str = "kokoro"             # kokoro (local) | edge (online: o texto vai à Microsoft)
    claude_edge_voice: str = "pt-BR-FranciscaNeural"
    claude_silence: float = 1.6            # segundos de silêncio que encerram a fala
    claude_no_speech: float = 10.0         # desiste se ninguém falar
    claude_max_record: float = 120.0
    claude_stt_command: str = ""           # vazio = Superwhisper; ou comando que recebe o .wav e imprime o texto
    # Second brain: the ai-memory MCP server (wiki with search) and the Obsidian vault.
    claude_memory: bool = True
    claude_memory_url: str = "http://127.0.0.1:49474/mcp"
    claude_memory_workspace: str = "default"
    claude_memory_project: str = "secondbrain"
    claude_vault: str = "~/vault/secondbrain"  # "" = no file access
    # Skills de ~/.claude/skills que o agente de voz carrega (o install.sh monta o plugin a partir desta lista).
    claude_skills: list[str] = field(default_factory=lambda: ["study-brain", "project-brain", "idea-brain", "article-brain"])
    claude_voice_en: str = "af_heart"      # voz do trecho entre « » (aula de inglês)
    claude_speed_en: float = 0.9
    claude_no_speech_aula: float = 25.0    # em aula o aluno tem mais tempo para pensar
    claude_idle_minutes: float = 10.0      # sem fala por esse tempo, desliga a escuta (0 = nunca; aula = 3x)
    claude_session_mode: str = "off"       # off | interview | meet | training (abre a sessão ao ligar a escuta)
    claude_continuous: bool = True         # volta a ouvir depois de responder, até desligar

    network_enabled: bool = True
    network_interval_seconds: float = 20.0
    network_timeout_seconds: float = 5.0

    # --- live --------------------------------------------------------------
    live_model: str = "gpt-live-1"
    live_voice: str = "marin"
    live_backend_model: str = "gpt-5.6-terra"
    live_sample_rate: int = 24000
    live_max_output_tokens: int = 2048
    live_reasoning_effort: str = "low"
    # Priority processing costs more; keep it an explicit deployment choice.
    live_service_tier: str = "default"
    live_max_parallel_tools: int = 4
    live_browser_enabled: bool = True
    live_browser_max_turns: int = 8
    live_browser_timeout_seconds: float = 90.0
    live_browser_max_output_tokens: int = 1024
    live_playback_buffer_ms: int = 120
    # Personal sources used by "my news"; empty means ask rather than invent.
    news_sources: list[str] = field(default_factory=list)
    # A connected Live session is billed by time, including silence.
    live_max_session_seconds: float = 1800.0
    live_typed_idle_seconds: float = 15.0

    # Durable, isolated work. These budgets are independent of voice sessions.
    tasks_enabled: bool = True
    tasks_provider: str = "codex"  # responses calls the OpenAI API per token; choose it explicitly
    tasks_model: str = "gpt-6-astra"
    tasks_root: str = ""  # default: STATE_DIR / tasks
    tasks_max_active: int = 1
    tasks_timeout_seconds: int = 1800
    tasks_max_model_calls: int = 24
    tasks_max_output_tokens: int = 8192
    tasks_command_timeout_seconds: int = 600
    tasks_max_log_bytes: int = 8 * 1024 * 1024

    # --- ears --------------------------------------------------------------
    # There is no mode. Listening is off when the daemon starts and only the
    # toggle turns it on — see RETIRED_KEYS. An always-on microphone is not a
    # setting worth having on a machine that streams room audio to an API.
    device: str = ""  # PipeWire target; empty means the default source
    # Whether the microphone stays live while she is speaking.
    #
    # Off by default, and the default matters: with speakers, her voice leaves
    # the room and comes back into an open mic. The server's turn detection
    # hears it, cancels the reply mid-word, and transcribes it as the user —
    # echoed speech can be mistaken for a new instruction and executed.
    #
    # Turn it on if you wear headphones, or if you have set up PipeWire's
    # echo-cancel module — then you get to interrupt her mid-sentence, which is
    # the thing this costs.
    barge_in: bool = False

    # --- realtime ----------------------------------------------------------
    # These live under [realtime] in the config file; the loader prefixes that
    # section's keys, because `model` already means the planner model.
    realtime_model: str = "gpt-realtime-2.1"
    realtime_voice: str = "marin"
    realtime_turn_detection: str = "semantic_vad"
    realtime_sample_rate: int = 24000
    # Transcribes YOUR audio back to us. Off by default upstream, so without it
    # the log records what the assistant said and nothing about what was asked —
    # which makes a misheard command impossible to tell from a bad decision.
    # Empty string disables it. Shape verified against the live API:
    # session.audio.input.transcription = {"model": ...}
    realtime_transcribe_model: str = "gpt-4o-mini-transcribe"

    # --- hands -------------------------------------------------------------
    allow_shell: bool = False
    confirm_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_CONFIRM))
    deny_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_DENY))
    confirm_patterns_replace: bool = False
    deny_patterns_replace: bool = False
    confirm_words: list[str] = field(default_factory=lambda: ["confirm", "yes do it", "go ahead"])
    cancel_words: list[str] = field(default_factory=lambda: ["cancel", "never mind", "nevermind"])

    # --- mouth -------------------------------------------------------------
    notify: bool = True
    speak: bool = False  # TTS replies, needs piper or espeak-ng
    tts_command: str = ""

    # --- misc --------------------------------------------------------------
    dry_run: bool = False
    verbose: bool = False
    unknown_keys: list[str] = field(default_factory=list)
    retired_keys: list[str] = field(default_factory=list)


def load(path: Path | None = None, **overrides) -> Config:
    """Load config.toml, then apply keyword overrides (CLI flags win)."""
    path = path or CONFIG_FILE
    data: dict = {}
    if path.exists():
        with path.open("rb") as fh:
            raw = tomllib.load(fh)
        for key, value in raw.items():
            if isinstance(value, dict):
                prefix = f"{key}_" if key in PREFIXED_SECTIONS else ""
                data.update({f"{prefix}{k}": v for k, v in value.items()})
            else:
                data[key] = value

    known = {f.name for f in Config.__dataclass_fields__.values()}
    unknown = sorted(set(data) - known - set(RETIRED_KEYS))
    cfg = Config(**{k: v for k, v in data.items() if k in known})
    cfg.unknown_keys = unknown
    cfg.retired_keys = sorted(set(data) & set(RETIRED_KEYS))

    for key, builtin in LIST_UNION_KEYS.items():
        if key in data and not data.get(f"{key}_replace", False):
            merged = list(dict.fromkeys([*builtin, *data[key]]))
            cfg = replace(cfg, **{key: merged})

    return replace(cfg, **{k: v for k, v in overrides.items() if v is not None})


def _secure_mkdir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def ensure_dirs() -> None:
    for directory in (CONFIG_DIR, CACHE_DIR, STATE_DIR, RUNTIME_DIR):
        _secure_mkdir(directory)


def dir_is_private(path: Path) -> bool:
    try:
        st = path.stat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(st.st_mode)
        and (st.st_mode & 0o077) == 0
        and st.st_uid == os.getuid()
    )


def warn_env_permissions(warnings: list[str]) -> None:
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
