"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import shutil
import textwrap
import subprocess
import sys
from pathlib import Path

from . import __version__, audio, capabilities, config as cfg, intents, usage
from .session import daemon_running, send_control

LISTEN_ACTIONS = ("toggle", "start", "stop", "quit", "confirm", "cancel", "say", "answer", "keep", "ask", "end", "clear")


def _bold(text: str) -> str:
    return f"\033[1m{text}\033[0m" if sys.stdout.isatty() else text


def _tick(ok: bool) -> str:
    return "\033[32m✓\033[0m" if ok and sys.stdout.isatty() else ("✓" if ok else "✗")


# --- commands ---------------------------------------------------------------

def cmd_run(args, config) -> int:
    if config.engine != "claude":
        print(f"unknown voice engine: {config.engine} (this project only has the claude engine)", file=sys.stderr)
        return 1
    from . import claude_engine
    return claude_engine.run(config)


def voice_summary(config) -> str:
    """Which voice speaks, and what leaves the machine (the microphone audio never does)."""
    if config.claude_tts == "edge":
        return (f"voice Edge {config.claude_edge_voice}, speed {config.claude_speed:g} "
                f"(reply TEXT goes to Microsoft; Kokoro {config.claude_voice} is the fallback); "
                "your microphone audio stays on this machine")
    return (f"voice Kokoro {config.claude_voice}, speed {config.claude_speed:g}; "
            "audio and reply text stay on this machine")


def cmd_listen(args, config) -> int:
    command = args.action
    if args.action == "say":
        if not args.words:
            print("error: listen say needs some text", file=sys.stderr)
            return 1
        command = "say " + " ".join(args.words)
    elif args.action == "ask":
        if not args.words:
            print("error: listen ask needs some text", file=sys.stderr)
            return 1
        command = "ask " + " ".join(args.words)
    elif args.action == "answer" and args.words:
        command = "answer " + args.words[0]  # answer | clarify | recap | followup
    try:
        print(send_control(command))
    except (ConnectionError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_settings(args, config) -> int:
    from . import settings
    try:
        if args.action == "get":
            print(json.dumps(settings.describe()))
        elif args.action == "set":
            settings.set_value(args.key, args.value)
            print("ok")
        elif args.action == "restart":
            settings.restart_voice()
            print("ok")
        else:
            settings.toggle_panel()
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_intents(args, config) -> int:
    """List the local shortcuts, or show what a phrase would run (nothing is executed)."""
    available, problems = intents.load(config)
    for problem in problems:
        print(f"ignored: {problem}", file=sys.stderr)
    if args.action == "test":
        phrase = " ".join(args.words)
        hit = intents.match(phrase, available)
        print(f"normalised: {intents.normalize(phrase)!r}")
        if not hit:
            print("no shortcut: this phrase would go to the model")
            return 1
        intent, call = hit
        print(f"shortcut {intent.name} ({intent.source}): {intent.tool} {json.dumps(call, ensure_ascii=False)}")
        return 0
    state = "on" if config.intents_enabled else "off ([intents] enabled = true turns it on)"
    print(f"local shortcuts: {state}; sessions and lessons never use them")
    for intent in available:
        print(f"  {intent.name:<16} {intent.source:<8} {intent.tool} {json.dumps(intent.args, ensure_ascii=False)}")
    return 0


def cmd_task(args, config) -> int:
    from .tasks import TaskManager
    try:
        manager = TaskManager(config)
        action = args.task_action
        if action == "submit":
            spec = json.loads(Path(args.spec).read_text())
            if config.dry_run:
                print(json.dumps({"dry_run": True, "spec": spec}))
                return 0
            result = manager.submit(**spec)
        elif action == "list":
            result = manager.list()
        elif action == "read":
            result = manager.read(args.task_id, args.path, args.offset)
        elif config.dry_run and action in {"cancel", "resume"}:
            result = {"dry_run": True, "action": action, "task_id": args.task_id}
        elif action == "resume":
            result = manager.resume(args.task_id, args.guidance)
        else:
            result = getattr(manager, action)(args.task_id)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, TypeError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"task error: {exc}", file=sys.stderr)
        return 1


def cmd_status(args, config) -> int:
    state: dict[str, object] = {"status": "stopped", "text": "", "icon": "󰍭"}
    if cfg.STATE_FILE.exists():
        try:
            state = json.loads(cfg.STATE_FILE.read_text())
        except json.JSONDecodeError:
            pass
    if not daemon_running():
        state["status"] = "stopped"
        state["icon"] = "󰍭"
        state["class"] = "stopped"
        state["text"] = ""
    if args.json:
        state["usage"] = usage.summary()
        print(json.dumps(state))
    else:
        print(f'{state["icon"]}  {state["status"]}'
              + (f'  —  {state["text"]}' if state.get("text") else ""))
        cost = usage.summary()
        last = cost.get("last")
        if last:
            today = cost["today"]
            tokens = today["input"] + today["output"] + today["cache_read"] + today["cache_write"]
            print(f'   {today["turns"]} turns today, {tokens} tokens, '
                  f'${today["usd"]:.4f}  (last: {last["model_turns"]} model turns, '
                  f'{last["input"]} in / {last["output"]} out, ${last["usd"]:.4f})')
    return 0


def cmd_manifest(args, config) -> int:
    print(capabilities.manifest(refresh=args.refresh))
    if args.refresh:
        print("\n# The desktop right now\n", file=sys.stderr)
    return 0


def cmd_map(args, config) -> int:
    from .discovery import lookup
    ok, output = lookup(args.topic, " ".join(args.query), args.limit, args.offset)
    print(output)
    return 0 if ok else 1


def cmd_doctor(args, config) -> int:
    print(_bold(f"omarchy-brain-voice {__version__}\n"))

    print(_bold("claude"))
    print(f"  → engine {config.engine}, provider {config.claude_provider}; no API key needed")
    from . import claude_engine
    skills = claude_engine._vault_skills()
    print(f"  {_tick(bool(skills))} vault skills for the voice agent: "
          f"{', '.join(skills) if skills else 'none (run ./install.sh)'}")
    from . import aula
    problem = aula.template_problem(config.claude_vault and Path(config.claude_vault).expanduser())
    print(f"  {_tick(problem is None)} lesson template" + (f": {problem}" if problem else ""))
    if config.tasks_enabled:
        from .tasks import validate_config
        try:
            validate_config(config)
            print(f"  → durable workers: {config.tasks_provider}; independent task budget {config.tasks_timeout_seconds}s")
            for executable in ("bwrap", "systemd-run"):
                print(f"  {_tick(bool(shutil.which(executable)))} task runtime {executable}")
        except ValueError as exc:
            print(f"  ✗ {exc}")
    if cfg.ENV_FILE.exists():
        mode = cfg.ENV_FILE.stat().st_mode & 0o777
        print(f"  {_tick(mode & 0o077 == 0)} {cfg.ENV_FILE} mode {mode:o}")
    else:
        print(f"  {_tick(False)} {cfg.ENV_FILE} missing")
    if cfg.SAFETY_ID_FILE.exists():
        print(f"  {_tick(True)} per-install safety identifier at {cfg.SAFETY_ID_FILE}")

    print(_bold("\nears"))
    if config.engine == "claude":
        problems = claude_engine.check_ready(config)
    else:
        problems = [f"unknown voice engine: {config.engine}"]
    if problems:
        for problem in problems:
            print(f"  {_tick(False)} {problem}")
    else:
        print(f"  {_tick(True)} all required tools present")
    print(f"  → Claude engine: {config.claude_provider} ({config.claude_model}); "
          f"dictation Superwhisper; {voice_summary(config)}")
    source = config.device or audio.default_source()
    print(f"  default input: {source or '(none)'}")
    print(f"  output:        {audio.default_sink() or '(none)'}")
    if config.barge_in:
        risk = audio.echo_risk(config)
        print(f"  {_tick(not risk)} barge_in is on — you can interrupt her mid-sentence")
        if risk:
            for line in textwrap.wrap(risk, 72):
                print(f"    {line}")
    else:
        print("  → the microphone is held shut while she speaks, so her own voice")
        print("    cannot come back in as yours. Set barge_in = true (headphones,")
        print("    or PipeWire echo-cancel) to interrupt her mid-sentence.")

    print(_bold("\nshortcuts"))
    available, intent_problems = intents.load(config)
    print(f"  → local shortcuts {'on' if config.intents_enabled else 'off'}: {len(available)} phrases skip the model"
          + ("" if config.intents_enabled else " (set [intents] enabled = true)"))
    for problem in intent_problems:
        print(f"  {_tick(False)} ignored: {problem}")

    print(_bold("\nhands"))
    for tool in ("hyprctl", "omarchy", "wtype", "ydotool", "notify-send", "uwsm-app"):
        print(f"  {_tick(bool(shutil.which(tool)))} {tool}")
    print(f"  shell tool: {'enabled' if config.allow_shell else 'disabled'}"
          f", {len(config.deny_patterns)} deny rules"
          f", {len(config.confirm_patterns)} confirm rules")
    if config.unknown_keys:
        print(f"  {_tick(False)} unknown config keys (ignored): {', '.join(config.unknown_keys)}")
    for key in config.retired_keys:
        # A setting that used to work is a different problem from a typo, and
        # deserves the reason rather than being lumped in with misspellings.
        print(f"  {_tick(False)} `{key}` no longer does anything — {cfg.RETIRED_KEYS[key]}")

    print(_bold("\nmanifest"))
    manifest = capabilities.manifest()
    versions = capabilities.system_versions()
    print(f"  {_tick(True)} {len(manifest)} chars, built from Omarchy {versions['omarchy']}")
    broken = capabilities.verify_essentials()
    if broken:
        print(f"  {_tick(False)} {len(broken)} common action(s) no longer resolve to an omarchy route:")
        for item in broken:
            print(f"      {item}")
    else:
        print(f"  {_tick(True)} all {len(capabilities.ESSENTIALS)} common actions resolve")
    broken_hypr = capabilities.verify_hypr_essentials()
    if broken_hypr:
        print(f"  {_tick(False)} {len(broken_hypr)} dispatcher example(s) no longer exist:")
        for item in broken_hypr:
            print(f"      {item}")
    else:
        print(f"  {_tick(True)} all {len(capabilities.HYPR_ESSENTIALS)} dispatcher examples exist")
    print(f"  cache: {cfg.CACHE_DIR}")

    print(_bold("\ndaemon"))
    running = daemon_running()
    print(f"  {_tick(running)} {'running' if running else 'not running'}"
          f"  ({cfg.SOCKET_PATH})")
    hard = [p for p in problems if "audio input" not in p and "loopback" not in p]
    return 1 if hard else 0


def cmd_log(args, config) -> int:
    if not cfg.LOG_FILE.exists():
        print("no log yet")
        return 0
    if args.follow:
        subprocess.run(["tail", "-f", str(cfg.LOG_FILE)])
    else:
        lines = cfg.LOG_FILE.read_text().splitlines()
        print("\n".join(lines[-args.lines:]))
    return 0


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="omarchy-brain-voice",
        description="Drive Omarchy by voice with the Claude engine.",
    )
    parser.add_argument("--version", action="version", version=f"omarchy-brain-voice {__version__}")
    parser.add_argument("-n", "--dry-run", action="store_true",
                        help="decide, but narrate actions instead of running them")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--config", type=Path, help="alternate config.toml")

    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("task", help="submit and manage durable coding/experiment workers")
    commands = p.add_subparsers(dest="task_action", required=True)
    command = commands.add_parser("submit", help="submit a JSON specification file")
    command.add_argument("spec")
    command.set_defaults(func=cmd_task)
    for action in ("list", "status", "read", "cancel", "resume"):
        command = commands.add_parser(action)
        if action != "list":
            command.add_argument("task_id")
        if action == "read":
            command.add_argument("path")
            command.add_argument("--offset", type=int, default=0)
        if action == "resume":
            command.add_argument("--guidance", default="")
        command.set_defaults(func=cmd_task)

    p = sub.add_parser("run", help="start the listening daemon")
    p.add_argument("--engine", choices=("claude",),
                   help="override the configured voice backend")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("listen", help="control a running daemon")
    p.add_argument("action", choices=list(LISTEN_ACTIONS))
    p.add_argument("words", nargs="*",
                   help="text for `listen say`")
    p.set_defaults(func=cmd_listen)

    p = sub.add_parser("settings", help="open the settings panel (or get/set/restart for the panel)")
    p.add_argument("action", nargs="?", default="toggle", choices=("toggle", "get", "set", "restart"))
    p.add_argument("key", nargs="?")
    p.add_argument("value", nargs="?")
    p.set_defaults(func=cmd_settings)

    p = sub.add_parser("intents", help="local voice shortcuts that skip the model (list, or test a phrase)")
    p.add_argument("action", nargs="?", default="list", choices=("list", "test"))
    p.add_argument("words", nargs="*", help="the phrase for `test`")
    p.set_defaults(func=cmd_intents)

    p = sub.add_parser("status", help="what the daemon is doing (for the bar)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("doctor", help="check every moving part")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("manifest", help="print what the model knows about this machine")
    p.add_argument("--refresh", action="store_true")
    p.set_defaults(func=cmd_manifest)

    from .discovery import TOPICS
    p = sub.add_parser("map", help="explore the installed Omarchy architecture without an API call")
    p.add_argument("topic", choices=TOPICS, nargs="?", default="overview")
    p.add_argument("query", nargs="*")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--offset", type=int, default=0)
    p.set_defaults(func=cmd_map)

    p = sub.add_parser("log", help="what it heard and did")
    p.add_argument("-n", "--lines", type=int, default=40)
    p.add_argument("-f", "--follow", action="store_true")
    p.set_defaults(func=cmd_log)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg.ensure_dirs()
    env_warnings = cfg.load_env_file()
    if args.command == "doctor":
        cfg.warn_env_permissions(env_warnings)
    config = cfg.load(
        args.config,
        dry_run=args.dry_run or None,
        verbose=args.verbose or None,
        engine=getattr(args, "engine", None),
    )
    return args.func(args, config)


if __name__ == "__main__":
    sys.exit(main())
