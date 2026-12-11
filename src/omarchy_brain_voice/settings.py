"""Settings panel backend: a short, safe list of [claude] options.

The panel (plugin/voice.settings) never touches config.toml itself. It calls
`omarchy-brain-voice settings get|set|restart|toggle`, and this module is the
only writer. Edits are made line by line so the comments in the file survive.

Deliberately NOT here: `provider` and the API key variable. Those decide what
is billed, and they are never changed from a click.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
import tomllib
from pathlib import Path

from .config import RUNTIME_DIR

CONFIG_PATH = Path(os.environ.get("OMARCHY_BRAIN_VOICE_CONFIG",
                                  Path.home() / ".config/omarchy-brain-voice/config.toml"))
TOGGLE_FILE = RUNTIME_DIR / "settings.toggle"

# key: (label, help, kind, choices-or-range, default)
SETTINGS = {
    "session_mode": ("Modo", "Ao ligar a escuta, abre a sessão no modo escolhido. Interview e Meet só anotam e respondem pelo botão "
                     "Responder. Training: a IA te entrevista em voz alta e dá nota.",
                     "choice", [("off", "Normal"), ("interview", "Interview"), ("meet", "Meet"), ("training", "Training")], "off"),
    "tts": ("Motor de voz", "Kokoro roda 100% no computador. Edge soa melhor, mas o texto da resposta vai à Microsoft.",
            "choice", [("kokoro", "Kokoro (local)"), ("edge", "Edge (online)")], "kokoro"),
    "edge_voice": ("Voz Edge", "Só português do Brasil.",
                   "choice", [("pt-BR-FranciscaNeural", "Francisca"), ("pt-BR-AntonioNeural", "Antonio")],
                   "pt-BR-FranciscaNeural"),
    "voice": ("Voz Kokoro", "Usada quando o motor é Kokoro, ou se a Edge falhar.",
              "choice", [("pf_dora", "Dora"), ("pm_alex", "Alex"), ("pm_santa", "Santa")], "pf_dora"),
    "speed": ("Velocidade da fala", "1.0 é normal; 1.1 fala 10% mais rápido.", "number", (0.8, 1.4, 0.05), 1.0),
    "silence": ("Silêncio que encerra a fala", "Segundos sem voz até o pedido ser enviado.",
                "number", (0.8, 4.0, 0.2), 1.6),
    "idle_minutes": ("Desligar a escuta após", "Minutos sem falar até desligar sozinha (0 = nunca).",
                     "number", (0, 60, 1), 10),
    "continuous": ("Continuar ouvindo", "Volta a ouvir depois de responder, até você desligar.", "bool", None, True),
    "model": ("Modelo", "Haiku é o mais econômico para o plano. Sonnet gasta o limite bem mais rápido.",
              "choice", [("claude-haiku-5-5", "Haiku 5.5 (recomendado)"), ("claude-sonnet-5-5", "Sonnet 5.5")],
              "claude-haiku-5-5"),
}


def _section_bounds(lines: list[str]) -> tuple[int, int]:
    start = next((i for i, l in enumerate(lines) if l.strip() == "[claude]"), -1)
    if start < 0:
        raise ValueError("config.toml has no [claude] section")
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\s*\[", lines[i])), len(lines))
    return start, end


def read_values() -> dict:
    data = tomllib.loads(CONFIG_PATH.read_text()) if CONFIG_PATH.exists() else {}
    section = data.get("claude", {})
    return {k: section.get(k, spec[4]) for k, spec in SETTINGS.items()}


# Set from the dock (its mode menu), so the panel does not list them. `settings set` still accepts them.
DOCK_ONLY = frozenset({"session_mode"})


def describe() -> dict:
    values = read_values()
    items = []
    for key, (label, help_, kind, extra, default) in SETTINGS.items():
        if key in DOCK_ONLY:
            continue
        item = {"key": key, "label": label, "help": help_, "kind": kind, "value": values[key]}
        if kind == "choice":
            item["choices"] = [{"value": v, "label": l} for v, l in extra]
        elif kind == "number":
            item["min"], item["max"], item["step"] = extra
        items.append(item)
    return {"items": items}


def _validate(key: str, raw: str):
    if key not in SETTINGS:
        raise ValueError(f"unknown setting: {key}")
    _, _, kind, extra, _ = SETTINGS[key]
    if kind == "choice":
        if raw not in [v for v, _ in extra]:
            raise ValueError(f"{key}: {raw!r} is not an allowed choice")
        return raw
    if kind == "bool":
        if raw.lower() not in ("true", "false"):
            raise ValueError(f"{key}: expected true or false")
        return raw.lower() == "true"
    lo, hi, _ = extra
    number = float(raw)
    if not lo <= number <= hi:
        raise ValueError(f"{key}: {number} is outside {lo}..{hi}")
    return number


def _format(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.2f}".rstrip("0").rstrip(".") if value != int(value) else f"{value:.1f}"
    return json.dumps(value)


def set_value(key: str, raw: str) -> None:
    value = _validate(key, raw)
    text = CONFIG_PATH.read_text()
    lines = text.splitlines()
    start, end = _section_bounds(lines)
    pattern = re.compile(rf"^(\s*{re.escape(key)}\s*=\s*)([^#\n]*?)(\s*(#.*)?)$")
    for i in range(start + 1, end):
        m = pattern.match(lines[i])
        if m:
            lines[i] = f"{m.group(1)}{_format(value)}{m.group(3) or ''}"
            break
    else:
        last = max((i for i in range(start + 1, end) if lines[i].strip()), default=start)
        lines.insert(last + 1, f"{key} = {_format(value)}")
    out = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    tomllib.loads(out)  # never write a file that no longer parses
    tmp = CONFIG_PATH.with_suffix(".toml.tmp")
    tmp.write_text(out)
    tmp.replace(CONFIG_PATH)


def toggle_panel() -> None:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    TOGGLE_FILE.write_text(str(time.time()))


def restart_voice() -> None:
    subprocess.run(["systemctl", "--user", "restart", "omarchy-brain-voice"], check=False)
