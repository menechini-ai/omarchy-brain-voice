"""Local voice shortcuts: short, exact phrases that run a desktop tool without a model call.

"abre o terminal" does not need Claude: the phrase maps to one `omarchy launch terminal`. A
shortcut is matched on the whole normalised phrase (never on a keyword inside a longer sentence),
and it runs through `Executor.call`, the same policy gate as every model tool call, so deny and
confirm rules still apply. Anything that does not match goes to the model as before.

Off by default (`[intents] enabled = true`). The engine skips this module during sessions
(Meet, Interview, Training) and lessons, where nothing should run from a heard phrase.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Tools a shortcut may call. No shell, typing, clipboard or tasks: a phrase misheard by dictation
# must not reach anything that can do damage.
ALLOWED_TOOLS = ("launch_app", "omarchy_cli", "hypr_dispatch")

_WAKE = re.compile(r"^(?:(?:ei|oi|ola|e)\s+)?oma\s+")
_LEAD = re.compile(r"^(?:(?:por favor|pode|poderia|consegue|vamos)\s+)+")
_TAIL = re.compile(r"(?:\s+(?:por favor|agora|ai|ae))+$")

_NUMBERS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
            "seis": 6, "sete": 7, "oito": 8, "nove": 9}


def normalize(text: str) -> str:
    """Lowercase, no accents or punctuation, one space, without a wake word or politeness."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    plain = "".join(c for c in decomposed if not unicodedata.combining(c)).lower()
    plain = re.sub(r"[^a-z0-9 ]+", " ", plain)
    plain = " ".join(plain.split())
    plain = _WAKE.sub("", plain)
    plain = _LEAD.sub("", plain)
    plain = _TAIL.sub("", plain)
    return plain.strip()


@dataclass(frozen=True)
class Intent:
    name: str
    pattern: re.Pattern[str]
    tool: str
    args: dict
    reply: str = "Pronto."
    source: str = "builtin"

    def matches(self, phrase: str) -> dict | None:
        found = self.pattern.fullmatch(phrase)
        if not found:
            return None
        return {k: v for k, v in found.groupdict().items() if v is not None}

    def build(self, groups: dict) -> dict | None:
        """Fill the argument template. None when a captured value is not usable."""
        args = dict(self.args)
        if "workspace" in groups:
            word = groups["workspace"]
            number = int(word) if word.isdigit() else _NUMBERS.get(word)
            if number is None or not 1 <= number <= 9:
                return None
            args = {k: v.replace("{n}", str(number)) if isinstance(v, str) else v for k, v in args.items()}
        return args


def _p(expr: str) -> re.Pattern[str]:
    return re.compile(expr)


_OPEN = r"(?:abre|abrir|abra)"
_CLOSE = r"(?:fecha|fechar|feche)"
_GO = r"(?:vai|ir|va|muda|mude|troca|troque)"
_BACK = r"(?:vai|ir|va|muda|mude|troca|troque|volta|voltar|volte)"
_UP = r"(?:aumenta|aumentar|aumente|sobe|subir|suba)"
_DOWN = r"(?:abaixa|abaixar|abaixe|diminui|diminuir|diminua|baixa|baixar|baixe)"
_MUTE = r"(?:muta|mutar|mute|silencia|silenciar|silencie)"
_PUT = r"(?:coloca|colocar|coloque|bota|botar|bote|poe|por|ponha|deixa|deixar|deixe|ativa|ativar|ative|entra|entrar|entre)"
_WORKSPACE = r"(?:area de trabalho|area|workspace|espaco(?: de trabalho)?)"
_NEXT = r"(?:proxima|seguinte)"
_PREV = r"(?:anterior)"

BUILTIN = (
    Intent("terminal", _p(rf"{_OPEN} (?:um |o )?terminal(?: novo)?"),
           "omarchy_cli", {"command": "launch terminal"}, "Abrindo o terminal."),
    Intent("browser", _p(rf"{_OPEN} (?:o )?(?:navegador|browser|chrome)"),
           "omarchy_cli", {"command": "launch browser"}, "Abrindo o navegador."),
    Intent("files", _p(rf"{_OPEN} (?:o |os )?(?:gerenciador de )?arquivos"),
           "omarchy_cli", {"command": "launch files"}, "Abrindo os arquivos."),
    Intent("close-window", _p(rf"{_CLOSE} (?:a |essa |esta )?janela(?: atual)?"),
           "hypr_dispatch", {"lua": "hl.dsp.window.close()"}, "Janela fechada."),
    Intent("workspace",
           _p(rf"{_GO} (?:para|pra) (?:a |o )?{_WORKSPACE}(?: numero)? (?P<workspace>[a-z0-9]+)"),
           "hypr_dispatch", {"lua": 'hl.dsp.focus({ workspace = "{n}" })'}, "Pronto."),
    Intent("next-workspace", _p(rf"(?:(?:{_GO}) (?:para|pra) (?:a |o )?)?{_NEXT} {_WORKSPACE}"),
           "hypr_dispatch", {"lua": 'hl.dsp.focus({ workspace = "m+1" })'}, "Próxima área de trabalho."),
    Intent("prev-workspace", _p(rf"(?:(?:{_BACK}) (?:para|pra) (?:a |o )?)?{_WORKSPACE} {_PREV}"),
           "hypr_dispatch", {"lua": 'hl.dsp.focus({ workspace = "m-1" })'}, "Área de trabalho anterior."),
    Intent("next-window", _p(rf"(?:(?:{_GO}) (?:para|pra) (?:a )?)?{_NEXT} janela"),
           "hypr_dispatch", {"lua": "hl.dsp.window.cycle_next()"}, "Próxima janela."),
    Intent("prev-window", _p(rf"(?:(?:{_BACK}) (?:para|pra) (?:a )?)?janela {_PREV}"),
           "hypr_dispatch", {"lua": 'hl.dsp.window.cycle_next({ next = false })'}, "Janela anterior."),
    Intent("fullscreen",
           _p(rf"(?:{_PUT} (?:a )?(?:janela )?(?:em )?(?:modo )?tela cheia|(?:modo )?tela cheia)"),
           "hypr_dispatch", {"lua": 'hl.dsp.window.fullscreen({ mode = "fullscreen" })'}, "Tela cheia alternada."),
    Intent("maximize", _p(r"(?:maximiza|maximizar|maximize)(?: (?:a )?janela)?"),
           "hypr_dispatch", {"lua": 'hl.dsp.window.fullscreen({ mode = "maximized" })'}, "Janela maximizada."),
    Intent("float-window", _p(rf"(?:{_PUT}|alterna|alternar|alterne) (?:a )?(?:janela )?(?:flutuante|em modo flutuante)"),
           "hypr_dispatch", {"lua": 'hl.dsp.window.float({ action = "toggle" })'}, "Modo flutuante alternado."),
    Intent("scratchpad", _p(rf"(?:{_OPEN}|mostra|mostrar|mostre|alterna|alternar|alterne) (?:o )?scratchpad"),
           "hypr_dispatch", {"lua": 'hl.dsp.workspace.toggle_special("scratchpad")'}, "Scratchpad alternado."),
    Intent("lock", _p(r"(?:tranca|trancar|tranque|bloqueia|bloquear|bloqueie) "
                         r"(?:a tela|o computador|o pc|a sessao|a maquina)"),
           "omarchy_cli", {"command": "system lock"}, "Tela bloqueada."),
    Intent("screenshot",
           _p(r"(?:tira|tirar|tire) (?:um |uma )?(?:print|screenshot|captura)(?: (?:de|da) tela)?|"
              r"(?:captura|capturar|capture) (?:a )?tela(?: inteira)?"),
           "omarchy_cli", {"command": "capture screenshot fullscreen save"}, "Print salvo."),
    Intent("volume-up", _p(rf"{_UP} (?:o )?(?:volume|som)"),
           "omarchy_cli", {"command": "audio output volume raise"}, "Volume mais alto."),
    Intent("volume-down", _p(rf"{_DOWN} (?:o )?(?:volume|som)"),
           "omarchy_cli", {"command": "audio output volume lower"}, "Volume mais baixo."),
    Intent("volume-mute", _p(rf"{_MUTE} (?:o )?(?:volume|som|audio)"),
           "omarchy_cli", {"command": "audio output volume mute-toggle"}, "Som alternado."),
    Intent("brightness-up", _p(rf"{_UP} (?:o )?brilho"),
           "omarchy_cli", {"command": "brightness display +10%"}, "Mais brilho."),
    Intent("brightness-down", _p(rf"{_DOWN} (?:o )?brilho"),
           "omarchy_cli", {"command": "brightness display 10%-"}, "Menos brilho."),
)
# Deliberately absent: muting the microphone. The daemon listens through it, so a mute by voice
# could not be undone by voice.


def custom_intents(entries) -> tuple[list[Intent], list[str]]:
    """Build shortcuts from `[[intents.custom]]` entries; returns (intents, problems)."""
    intents: list[Intent] = []
    problems: list[str] = []
    taken: dict[str, str] = {}
    for index, entry in enumerate(entries or [], 1):
        label = f"intents.custom #{index}"
        if not isinstance(entry, dict):
            problems.append(f"{label}: not a table")
            continue
        says = entry.get("say")
        says = [says] if isinstance(says, str) else says
        tool, args = entry.get("tool"), entry.get("args")
        if not isinstance(says, list) or not says or not all(isinstance(s, str) and normalize(s) for s in says):
            problems.append(f"{label}: 'say' must be a phrase or a list of phrases")
            continue
        if tool not in ALLOWED_TOOLS:
            problems.append(f"{label}: tool must be one of {', '.join(ALLOWED_TOOLS)}")
            continue
        if not isinstance(args, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in args.items()):
            problems.append(f"{label}: 'args' must be a table of text values")
            continue
        reply = entry.get("reply", "Pronto.")
        if not isinstance(reply, str):
            problems.append(f"{label}: 'reply' must be text")
            continue
        phrases = list(dict.fromkeys(normalize(s) for s in says))
        duplicate = next((p for p in phrases if p in taken), None)
        if duplicate:
            problems.append(f"{label}: phrase {duplicate!r} is already used by {taken[duplicate]}")
            continue
        for phrase in phrases:
            taken[phrase] = label
        pattern = "|".join(re.escape(p) for p in phrases)
        intents.append(Intent(f"custom-{index}", re.compile(pattern), tool, dict(args), reply, "custom"))
    return intents, problems


def load(config) -> tuple[list[Intent], list[str]]:
    custom, problems = custom_intents(getattr(config, "intents_custom", []))
    return [*custom, *BUILTIN], problems  # the user's own phrases win over the built-ins


def match(text: str, intents) -> tuple[Intent, dict] | None:
    """The first shortcut whose pattern is the whole phrase, with its ready-to-run arguments."""
    phrase = normalize(text)
    if not phrase or len(phrase) > 80:
        return None
    for intent in intents:
        groups = intent.matches(phrase)
        if groups is None:
            continue
        args = intent.build(groups)
        if args is not None:
            return intent, args
    return None
