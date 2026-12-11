# omarchy-brain-voice

Voice control for the Omarchy desktop. Ask OMA to move windows, open applications,
read a page, or manage a background task. By default in this project, Claude (through your
Claude Code login) plans and replies while the microphone, speech-to-text and voice run on your
machine; OpenAI Realtime or Live are optional engines. Local tools carry out desktop
actions through a policy gate.

**Experimental · Omarchy with Lua-based Hyprland · Python 3.11+ · MIT**

## Install (Claude engine + second brain)

This repository holds the voice code, `install.sh`, bootstrap and docs, plus the
[`second-brain-kit/`](second-brain-kit/README.md) folder: skills, vault note templates, an example
`CLAUDE.md` (with `<SEU_NOME>`) and an example `config.toml`. No personal data.

1. Clone the repository:

       git clone https://github.com/menechini-ai/omarchy-brain-voice.git

2. Download voices and models, and copy the skills and templates (nothing is overwritten):

       cd omarchy-brain-voice
       tools/bootstrap-claude-engine.sh --personal second-brain-kit

3. Install:

       ./install.sh

Then edit `~/.claude/CLAUDE.md` and `~/.config/omarchy-brain-voice/config.toml`. Full guide:
[docs/claude-engine-setup.md](docs/claude-engine-setup.md).

Keep your own filled-in `CLAUDE.md` and config in a separate private repository, never in
this one.

## Before publishing

    python3 tools/check_public_files.py --staged     # what you are about to commit
    python3 tools/check_public_files.py --history    # every past commit

It blocks API keys, tokens, `/home/<user>` paths, personal e-mails and any term listed in
`~/.config/brain-voice/deny-terms.txt` (one per line, kept outside the repo).

## What it does

- Controls applications, windows, workspaces, and desktop settings.
- Reads browser pages and managed terminals, with OCR when text is unavailable.
- Discovers commands, shortcuts, and applications from your installed system.
- Supports Realtime voice and an optional Live backend with delegated tasks.
- Runs durable coding and analysis tasks with saved artifacts and verification.
- Takes notes in meetings and interviews (silent; the AI answers only when you ask), trains
  you for technical interviews out loud, and writes a structured note with summary, decisions,
  action items, open questions and risks into your vault. See [Sessions](docs/sessions.md).

Example requests:

- “Move this window to workspace three.”
- “Open a terminal beside the browser.”
- “Read the current page.”
- “Look at this connector.”
- “Tell me when the build finishes.”

OMA starts muted. With `engine = "claude"`, microphone audio stays on the machine and only the
transcribed text goes to Claude; with the optional OpenAI engines, microphone audio goes to OpenAI.
Page text, screenshots, and tool results may also be sent when a task uses them.
Cloud API usage is billed to your account. Read the [security policy](SECURITY.md) before
using an agent with your desktop and signed-in applications.

## Install

You need an Omarchy desktop, Python 3.11 or later, PipeWire with a working
microphone/output device, and either a Claude Code login (`engine = "claude"`) or an OpenAI API key
with access to the configured models (optional OpenAI engines). The installer can install Arch's
`python-websockets` package, which only the OpenAI engines need. Individual
tools may also need `tmux`, `wtype`, `ydotool`, `grim`, or `tesseract`; `doctor`
reports available desktop capabilities.

```sh
git clone https://github.com/menechini-ai/omarchy-brain-voice.git
cd omarchy-brain-voice
./install.sh
```

Run the installer as your desktop user. It copies the application and asks before
adding the bar widget, the panels (voice dock, transcript card, settings card), the systemd
user service, keybindings, or optional `omarchy brain-voice` command aliases. It preserves existing configuration and backs up
keybindings before editing them.

Add your API key to `~/.config/omarchy-brain-voice/env` using your editor:

```sh
OPENAI_API_KEY=your-api-key
```

Keep that file private (`chmod 600 ~/.config/omarchy-brain-voice/env`). A key exported
only in a terminal is not automatically available to the systemd service.

```sh
omarchy-brain-voice doctor
systemctl --user start omarchy-brain-voice  # if you installed the user service
```

Without the service, run `omarchy-brain-voice run` in a terminal. Press
**Super + Shift + V** if you installed the binding, or click the bar widget, to
toggle listening. **Super + Alt + V** opens the settings card and **Super + Alt + R** asks the
AI to answer the last heard question (Meet and Interview modes). The indicator shows listening, working, and confirmation states.
Clicking it while a confirmation is pending confirms the held action.

## Everyday commands

| Command | Purpose |
| --- | --- |
| `omarchy-brain-voice listen toggle` | Start or stop listening in the running daemon |
| `omarchy-brain-voice listen confirm` | Confirm a held action locally |
| `omarchy-brain-voice listen cancel` | Cancel a held confirmation; Live also cancels unstarted tool calls |
| `omarchy-brain-voice listen answer [clarify\|recap\|followup]` | Meet and Interview: answer from the last heard lines |
| `omarchy-brain-voice listen ask "question"` | Meet and Interview: ask about the conversation |
| `omarchy-brain-voice listen end` / `keep` | End the open session with a summary / keep it open after the inactivity warning |
| `omarchy-brain-voice settings [toggle\|get\|set KEY VALUE\|restart]` | The settings card from a terminal |
| `omarchy-brain-voice say "open a terminal"` | Send a typed request to the one-shot planner |
| `omarchy-brain-voice --dry-run say "open a terminal"` | Preview changing actions; still permits read-only queries and API use |
| `omarchy-brain-voice status --json` | Inspect daemon state |
| `omarchy-brain-voice map` | Explore local capabilities without an API request |
| `omarchy-brain-voice log -f` | Follow private diagnostic logs |

Muting stops the recorder. It does not undo an action already started or cancel
independent background workers. Manage those with `omarchy-brain-voice task`.

## Configuration

Edit `~/.config/omarchy-brain-voice/config.toml`. The commented
[configuration example](share/config.example.toml) lists defaults and optional
settings. Restart the idle daemon after changes.

The Python application honors `XDG_CONFIG_HOME`, `XDG_STATE_HOME`,
`XDG_CACHE_HOME`, and `XDG_RUNTIME_DIR`. The installer, uninstaller, and supplied
service use the standard home-directory paths shown here. Custom XDG layouts or
an alternate install `PREFIX` need corresponding service/configuration changes.

Realtime is the default voice engine. To select Live:

```toml
[openai]
engine = "live"
```

See [Live setup](docs/live.md) for model access, session limits, audio behavior,
and switching engines. Shell execution is disabled by default. Confirmation
rules reduce mistakes but do not make desktop automation a sandbox.

For speakers, leave `barge_in = false` under `[ears]` to reduce echo-triggered
commands. Use headphones or configure PipeWire echo cancellation before enabling
interruptions; an [example configuration](share/echo-cancel.conf) is included.

## Claude engine (local voice, no OpenAI)

This is the engine this project is built around. `engine = "claude"` replaces the OpenAI audio API with local ears and mouth:
microphone, Silero VAD, Superwhisper dictation, Claude, then a voice. Audio never
leaves the machine; only the transcribed text goes to Claude. The voice is Edge by default
(`tts = "edge"`, the reply text goes to Microsoft); `tts = "kokoro"` is 100% local and is also the
fallback when Edge fails.

```toml
[openai]
engine = "claude"

[claude]
provider = "claude-code"   # uses your Claude Code login (no API key); or "api" + ANTHROPIC_API_KEY
model = "claude-haiku-5-5"
voice = "pm_alex"          # Kokoro pt-BR: pf_dora | pm_alex | pm_santa
```

Setup needs `~/.local/share/omarchy-brain-voice/tts-venv` (kokoro-onnx, piper-tts, onnxruntime),
the Kokoro model in `kokoro/` and `vad/silero_vad.onnx`. With `provider = "claude-code"` the
daemon removes `ANTHROPIC_API_KEY` from the environment of `claude`, so usage stays on the plan.

## Documentation and support

| Guide | Contents |
| --- | --- |
| [Sessions](docs/sessions.md) | Interview, Meet and Training modes, the dock and panels, notes, safety |
| [Claude engine setup](docs/claude-engine-setup.md) | Architecture and installing on another laptop (Portuguese) |
| [Live backend](docs/live.md) | Setup, usage controls, browser delegation, recovery |
| [Task workers](docs/task-workers.md) | Submit, inspect, cancel, and resume durable work |
| [Diagnostics](docs/diagnostics.md) | Troubleshooting, latency, and private logs |
| [System discovery](docs/omarchy-architecture.md) | How OMA reads the installed desktop's capabilities |
| [Security](SECURITY.md) | Data sharing, execution boundaries, private disclosure |
| [Contributing](CONTRIBUTING.md) | Development setup, tests, and pull requests |

For bugs, [open an issue](https://github.com/menechini-ai/omarchy-brain-voice/issues/new/choose)
with your versions, reproduction steps, and expected behavior. Review any excerpt
before attaching it. Report security vulnerabilities through the private process
in [SECURITY.md](SECURITY.md).

## Uninstall

From your clone, run `./uninstall.sh`. It removes the installed application and
integration, preserving configuration, logs, and task artifacts. Cancel active
background workers first. `./uninstall.sh --purge` also deletes
`~/.config/omarchy-brain-voice` and `~/.local/state/omarchy-brain-voice`. Custom XDG paths and
task roots outside those directories remain. The default cache is removed in
both modes.

## Development

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m unittest discover -s tests
```

The Python package provides `omarchy-brain-voice`; the installer
handles desktop integration.
Unit tests use synthetic inputs and mocked providers, plus local test sockets.
Paid API and real-desktop checks are separate, opt-in commands described in
[CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under the [MIT License](LICENSE).
