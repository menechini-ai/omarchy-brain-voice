<h1 align="center">omarchy-brain-voice</h1>

<p align="center">
  <strong>Voice control for the Omarchy desktop, with a Claude engine, meeting and interview sessions, and a second-brain kit</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License"/>
  <img src="https://img.shields.io/badge/status-experimental-orange" alt="Status"/>
  <a href="https://github.com/menechini-ai/omarchy-brain-voice/actions/workflows/ci.yml"><img src="https://github.com/menechini-ai/omarchy-brain-voice/actions/workflows/ci.yml/badge.svg" alt="CI"/></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#features">Features</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#installation--usage">Installation & Usage</a> •
  <a href="#configuration">Configuration</a> •
  <a href="#built-in-tools">Built-in Tools</a> •
  <a href="#permissions--security">Permissions & Security</a> •
  <a href="#project-structure">Project Structure</a> •
  <a href="#running-tests">Running Tests</a> •
  <a href="#code-quality">Code Quality</a> •
  <a href="#documentation">Documentation</a>
</p>

---

## Overview

omarchy-brain-voice lets you talk to an Omarchy desktop: move windows, open applications, read a page,
manage a background task, or take notes in a meeting. By default Claude (through your Claude Code login,
so no API key) plans and replies, while the microphone, voice activity detection, dictation and the
voice run on your machine. Local tools carry out desktop actions through a policy gate.

On top of the assistant there are session modes: **Meet** and **Interview** stay silent and take notes,
**Training** interviews you out loud, and every session ends as a structured note in your Obsidian vault
(summary, decisions, action items, open questions, risks).

**Experimental. Omarchy with Lua-based Hyprland. Python 3.11+. MIT.**

### What's inside

| Feature | Description |
|---------|-------------|
| **Claude engine** | Local microphone, Silero VAD and Superwhisper dictation; only the transcribed text goes to Claude |
| **Desktop control** | Windows, workspaces, applications, terminals, screen reading and typing, behind a policy gate |
| **Session modes** | Meet, Interview and Training, with a dock, a transcript card and a settings card |
| **Structured notes** | Two-step summary with decisions, action items (owner and deadline), open questions and risks |
| **Second-brain kit** | Skills, note templates and an example `CLAUDE.md` for an Obsidian vault with search (ai-memory) |
| **Background tasks** | Durable coding and analysis jobs with saved artifacts and verification |
| **Safety** | Locked tool sets per turn, redaction, confirmation rules and a publication guard |
| **CI** | Lint, tests on Python 3.11 and 3.14, secret scan and a privacy check on every push |

### Screenshots

Interview and Meet show two panels: what was heard on the left, the latest short answer on the
right. Drag the panel by its top strip to move it; the position is remembered.

<p align="center">
  <img src="docs/images/interview-panels.png" alt="Interview mode: the transcript panel on the left and the answer panel on the right" width="820"/>
</p>

The dock sits at the bottom centre while listening is on: brain mark, an arrow that opens the mode
menu, level bars that follow your voice and the reply, and a stop button.

<p align="center">
  <img src="docs/images/dock.png" alt="The voice dock" width="300"/>
  &nbsp;&nbsp;
  <img src="docs/images/dock-menu.png" alt="The dock with its mode menu open" width="300"/>
</p>

## Features

### Voice engine

- **Local ears and mouth**: microphone, Silero VAD and Superwhisper dictation stay on the machine
- **Claude through your login**: `provider = "claude-code"` uses your Claude Code plan; the daemon removes `ANTHROPIC_API_KEY` from the environment of `claude`
- **Two voices**: Edge (online, the reply text goes to Microsoft) or Kokoro (100% local, also the fallback when Edge fails)
- **Starts muted**: nothing is captured until you toggle listening on; muting stops the recorder

### Desktop control

- Controls applications, windows, workspaces and desktop settings
- Reads browser pages and managed terminals, with OCR when text is unavailable
- Discovers commands, shortcuts and applications from your installed system
- **Local shortcuts** (off by default): short exact phrases such as "abre o terminal" or "aumenta o volume" run without a model call; see [Local voice shortcuts](docs/shortcuts.md)

### Sessions: Meet, Interview, Training

- **Meet and Interview** are silent: the AI never speaks, it only transcribes and takes notes. It answers only when you press **Responder**, using the last 8 heard lines, and only if there is a question
- **Training** is a technical interview out loud (senior SRE and AI infrastructure level) with a grade on each answer
- **Panels**: a dock with level bars, a mode menu and a stop button; in Meet and Interview two panels (transcript on the left, short speakable answer on the right) with Responder, Esclarecer, Recap and Pergunta de retorno, movable by dragging the top strip; a settings card (`Super + Alt + V`)
- **Safe by construction**: heard text is data from third parties; the turn has no desktop, write, skill or web tools

See [Sessions](docs/sessions.md).

### Notes and second brain

- **Two-step summary**: every 40 heard lines a partial summary extracts decisions, actions, open questions and risks; the final summary merges them without repeating
- **Evidence time**: each item ends with the time of the line that supports it
- **Recovery**: an interrupted session is summarized on the next start; unchecked items from the last notes are listed when a session opens
- **Vault integration**: notes go to `meetings/` and `interviews/` using the templates in the vault; the kit brings skills for study, ideas, projects, articles and forms (including job applications reviewed before submit)

### Background tasks

- Durable coding, experiment and analysis jobs in a bubblewrap sandbox, with logs and result artifacts
- Submit, inspect, cancel and resume with `omarchy-brain-voice task`; see [Task workers](docs/task-workers.md)

## How It Works

```
Super+Shift+V (listen on/off)
        |
 microphone -> Silero VAD (local) -> Superwhisper dictation (local) -> text
        |
 omarchy-brain-voice daemon (systemd user service)
        |   claude_engine.py picks the turn mode and the tool set
        v
 claude -p  (Claude Code login, Haiku)
        |   desktop tools (MCP), memory (ai-memory), web search (research turns only)
        v
 reply text -> voice (Edge online, Kokoro local fallback)
```

### Turn modes

Every turn runs in one mode, enforced in code (the test suite builds the `claude` command and checks it):

| Mode | Allows | Denies |
|------|--------|--------|
| research | web search and fetch, memory | all desktop tools |
| control | desktop tools, memory | web search and fetch |
| lesson without authorization | like control | desktop network tools as well |
| silent session (Meet, Interview) | session tools, vault read, read-only memory | desktop, file writing, skills, web |

### Tool execution flow

```
Model asks for a tool -> policy gate (allow / confirm / deny)
  -> held for "confirm" or "cancel" by voice when the action is sensitive
  -> tool runs on the desktop -> result returned to the model -> spoken reply
```

### Session lifecycle

1. Choose a mode in the dock menu or the settings card, then toggle listening
2. Heard lines are transcribed into the note; the model is not called
3. **Responder** (or `Super + Alt + R`) answers the last question from the last 8 lines
4. Partial summaries run every 40 lines with the Haiku model
5. **Encerrar** (two clicks) or `listen end` writes the final note and returns to Normal mode

## Architecture

### Core components

1. **Claude engine** (`src/omarchy_brain_voice/claude_engine.py`): conversation loop, turn modes, tool allow-lists, partial and orphan summaries, inactivity handling
2. **Sessions** (`sessao.py`): session state, note rendering from the vault templates, partial summaries, recovery, a lock around every state write
3. **Lessons** (`aula.py`): teacher mode that records only your questions in a lesson note
4. **Daemon and control** (`session.py`, `cli.py`): control socket (owner-only), `listen` and `settings` commands
5. **Desktop tools** (`tools/` — `policy.py` and the tools themselves —, `security.py`, `keys.py`, `page_text.py`): the tools above and the data-only parser for Hyprland dispatchers
6. **Tasks** (`tasks.py`, `task_worker.py`): durable workers with a bubblewrap sandbox
7. **Panels** (`plugin/`): Quickshell plugins for the bar widget, dock, transcript card and settings card
8. **Voice** (`bin/omarchy-brain-voice-speak`, `playback.py`): Edge and Kokoro synthesis, playback and barge-in
9. **Second-brain kit** (`second-brain-kit/`): skills, vault templates, example `CLAUDE.md` and configuration

### Design decisions

- **Mode locks live in code**, not only in the prompt, and are proven by tests
- **The note is written by the daemon**, never by the model; the model delivers the summary and the lists
- **Mutations of session state are serialized** with one lock, because turns, buttons and background summaries run on different threads
- **Cost**: Haiku through your plan; heard lines in Meet and Interview, and a Responder press with no question, cost no model call

## Installation & Usage

### Prerequisites

- An Omarchy desktop with Hyprland and Python 3.11 or later
- PipeWire with a working microphone and output device
- A Claude Code login (`engine = "claude"`); no API key is needed
- Superwhisper in Offline mode, FFmpeg and `git`
- Optional: `tmux`, `wtype`, `grim`, `tesseract` (`doctor` reports which capabilities are available)
- Optional clicking and scrolling: `ydotool` plus its user daemon (`systemctl --user enable --now ydotool`) and your user in the `input` group (`sudo usermod -aG input "$USER"`, then log out and back in). Hyprland has no click dispatcher, so `click_text` and wheel scrolling need it; `install.sh` offers to install and enable it. Without it, typing and shortcuts still work, but clicking a button or field does not.

### Installation

```sh
git clone https://github.com/menechini-ai/omarchy-brain-voice.git
cd omarchy-brain-voice

# One command: offers voices/models, skills, widgets, service and bindings
# (nothing is overwritten). Use --yes to answer yes to the optional steps.
./install.sh
```

To prepare only the voices, models, skills and templates first (or inspect with `--dry-run`),
run `tools/bootstrap-claude-engine.sh --personal second-brain-kit` before the installer.

Run the installer as your desktop user. It copies the application and asks before installing
`ydotool` (for clicks and scrolling), adding the bar widget and panels (voice dock, transcript card,
settings card), the systemd user service, the keybindings and the optional `omarchy brain-voice`
command aliases. It preserves existing configuration
and backs up keybindings before editing them. Afterwards edit `~/.claude/CLAUDE.md` and
`~/.config/omarchy-brain-voice/config.toml`; the full guide is
[docs/claude-engine-setup.md](docs/claude-engine-setup.md) (Portuguese). Keep your filled-in `CLAUDE.md`
and config in a private repository, never in this one.

```sh
omarchy-brain-voice doctor
systemctl --user start omarchy-brain-voice   # if you installed the user service
omarchy-restart-shell                        # loads the panels (the bar flickers)
```

Without the service, run `omarchy-brain-voice run` in a terminal.

### Keybindings

| Keys | Action |
|------|--------|
| `Super + Shift + V` | Toggle listening |
| `Super + Alt + V` | Open the settings card |
| `Super + Alt + R` | Answer the last heard question (Meet and Interview) |

### Everyday commands

| Command | Purpose |
|---------|---------|
| `omarchy-brain-voice listen toggle` | Start or stop listening in the running daemon |
| `omarchy-brain-voice listen confirm` / `cancel` | Confirm or cancel a held action |
| `omarchy-brain-voice listen answer [clarify\|recap\|followup]` | Meet and Interview: answer from the last heard lines |
| `omarchy-brain-voice listen ask "question"` | Meet and Interview: ask about the conversation |
| `omarchy-brain-voice listen end` / `keep` | End the open session with a summary / keep it after the inactivity warning |
| `omarchy-brain-voice settings [toggle\|get\|set KEY VALUE\|restart]` | The settings card from a terminal |
| `omarchy-brain-voice listen say "open a terminal"` | Send a typed request to the running daemon |
| `omarchy-brain-voice intents [test "phrase"]` | List the local shortcuts, or show what a phrase would run |
| `omarchy-brain-voice status --json` | Inspect daemon state |
| `omarchy-brain-voice map` | Explore local capabilities without an API request |
| `omarchy-brain-voice log -f` | Follow private diagnostic logs |
| `omarchy-brain-voice task ...` | Manage background workers |

Muting stops the recorder. It does not undo an action already started or cancel independent
background workers.

### Uninstall

From your clone, run `./uninstall.sh`. It removes the application, the bar widget, the panels and the
integration, keeping configuration, logs and task artifacts. `./uninstall.sh --purge` also deletes
`~/.config/omarchy-brain-voice` and `~/.local/state/omarchy-brain-voice`. Cancel active background
workers first.

## Configuration

Edit `~/.config/omarchy-brain-voice/config.toml`, or use the settings card (`Super + Alt + V`). The
commented [configuration example](share/config.example.toml) lists every default. Restart the daemon
after editing the file by hand.

### Claude engine

```toml
[openai]
engine = "claude"

[claude]
provider = "claude-code"            # your Claude Code login; "api" would bill per token
model = "claude-haiku-5-5"
tts = "edge"                        # edge = online | kokoro = 100% local
edge_voice = "pt-BR-FranciscaNeural"
voice = "pf_dora"                   # Kokoro, used as the fallback
session_mode = "off"                # off | interview | meet | training
idle_minutes = 10                   # inactivity before a session closes with a summary
```

Setup needs `~/.local/share/omarchy-brain-voice/tts-venv` (kokoro-onnx, onnxruntime), `edge-venv`
(edge-tts), the Kokoro model in `kokoro/` and `vad/silero_vad.onnx`. The bootstrap script and section 4 of the
[setup guide](docs/claude-engine-setup.md) describe how to create them; `install.sh` does not.

### Paths

The Python application honors `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME` and
`XDG_RUNTIME_DIR`. The installer, uninstaller and supplied service use the standard home-directory
paths. For speakers leave `barge_in = false` under `[ears]` to avoid echo-triggered commands; use
headphones or PipeWire echo cancellation first (an [example](share/echo-cancel.conf) is included).

## Built-in Tools

The Claude engine exposes these desktop tools to the model (31 in total, minus the ones a turn mode denies).

### Windows and applications

| Tool | Description |
|------|-------------|
| `hypr_query` | Read desktop state as JSON |
| `hypr_dispatch` | Run one Hyprland dispatcher given as literal arguments (never executable Lua) |
| `launch_app` | Start an application by desktop entry id |
| `compose_windows` | Open several windows and lay them out together |
| `reveal_window` | Focus a known window and read it in one ordered operation |
| `omarchy_cli` / `omarchy_help` | Run or explore Omarchy commands, shortcuts and applications |

### Reading and input

| Tool | Description |
|------|-------------|
| `read_screen` | OCR the text on screen |
| `read_page_text` / `open_page` | Read a visible browser window, or open a URL and read it |
| `read_terminal` / `list_terminals` / `run_in_terminal` | Read, list and use tmux panes |
| `watch_terminal` / `wait_for` | Wait until a command finishes or a condition holds |
| `click_text` / `scroll` / `type_text` / `send_shortcut` | Drive an application by sight and keyboard |
| `run_plan` | Run a batch of steps in one explicit window, verifying focus, pasted fields and screen changes; stops at the first failure |
| `clipboard` | Read or write the clipboard |
| `system_query` | Disk, memory, battery, network, audio, time and more |

### Background tasks and memory

| Tool | Description |
|------|-------------|
| `task_submit` / `task_list` / `task_status` / `task_read` | Delegate and inspect durable work |
| `task_cancel` / `task_resume` | Only on an explicit user request |
| `remember` | The notebook that outlives a session |

### Session tools (Meet, Interview, Training)

| Tool | Description |
|------|-------------|
| `sessao_iniciar` | Open a session note in the right vault folder |
| `sessao_nota` | Add a note, action or decision |
| `sessao_encerrar` | Deliver the summary and the lists; the daemon writes the note |

`web_search` and `close_search` open a browser window and stay denied in every mode: research uses the
agent's own search.

## Permissions & Security

Read the full [security policy](SECURITY.md) before using an agent with your desktop and signed-in
applications. In short:

- **Policy gate**: regex deny and confirmation rules, with local confirmation by voice or `listen confirm`. It reduces mistakes; it is not a sandbox
- **Fixed blocks**: `rm`, `unlink`, `find -delete`, `.env` files, keys, `.ssh`, `.aws` and credentials are denied without asking
- **Locked turns**: research, control and silent-session turns each get their own tool set, checked in code
- **Untrusted input**: page text, screenshots, tool results and heard speech can contain prompt injection and are treated as data
- **Data leaving the machine**: with the Claude engine only the transcribed text goes to Claude, plus the reply text to Microsoft when `tts = "edge"`. Microphone audio never leaves the machine
- **Tasks**: bubblewrap namespaces and a restricted filesystem, network off unless requested
- **Publication guard**: `tools/check_public_files.py` blocks keys, tokens, personal paths and e-mails; gitleaks runs in CI

Report vulnerabilities through [private vulnerability reporting](https://github.com/menechini-ai/omarchy-brain-voice/security/advisories/new).

## Project Structure

```
omarchy-brain-voice/
├── src/omarchy_brain_voice/   # daemon, engines, sessions, tools, tasks, config
├── bin/                       # omarchy-brain-voice, -mcp (tool bridge), -speak (voices)
├── plugin/                    # Quickshell plugins: voice.indicator (bar icon, shown only while in use), .orb (dock), .transcript, .settings
├── second-brain-kit/          # skills, vault templates, example CLAUDE.md and config
├── share/                     # config example, systemd unit, bindings snippet
├── omarchy/                   # `omarchy brain-voice ...` command aliases
├── docs/                      # sessions, setup (pt-BR), diagnostics, tasks, architecture
├── tools/                     # check_quality.py, check_public_files.py, bootstrap script
├── tests/                     # offline regression suite
├── evals/                     # optional model evaluations
├── install.sh / uninstall.sh
└── .github/workflows/ci.yml
```

## Running Tests

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e '.[dev]'

python -m unittest discover -s tests          # all tests
python -m unittest tests.test_sessao          # one module
```

The tests use synthetic inputs, mocked providers and local test sockets; they need no API key and no
running desktop. Sandbox tests are skipped where `bwrap` cannot create namespaces. Paid API and
real-desktop checks are separate, opt-in commands described in [CONTRIBUTING.md](CONTRIBUTING.md).

Agent evaluations live in [`evals/`](evals/README.md): `python3 evals/run_evals.py` runs the offline
contract checks by default, and `--live` enables the opt-in voice cases. The methodology, sets and
gates are described in [`evals/eval-plan.md`](evals/eval-plan.md).

## Code Quality

```sh
python tools/check_quality.py --all          # ruff, bandit, vulture, pyright (pinned versions)
shellcheck -x install.sh uninstall.sh share/install-paths.sh tools/bootstrap-claude-engine.sh .githooks/pre-commit .githooks/pre-push
python tools/check_public_files.py --staged  # what you are about to commit
python tools/check_public_files.py --history # every past commit
gitleaks git --redact --no-banner .          # secret scan, also run in CI
```

CI runs ShellCheck, lint, tests on Python 3.11 and 3.14, gitleaks and the privacy check on every
push and pull request. The project follows gitflow: branch from `develop` into `feature/<topic>` and open a pull
request; see [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

| Guide | Contents |
|-------|----------|
| [Local voice shortcuts](docs/shortcuts.md) | Phrases that skip the model, your own phrases, limits |
| [Sessions](docs/sessions.md) | Interview, Meet and Training, the dock and panels, notes, safety |
| [Claude engine setup](docs/claude-engine-setup.md) | Architecture and installing on another laptop (Portuguese) |
| [Task workers](docs/task-workers.md) | Submit, inspect, cancel and resume durable work |
| [Diagnostics](docs/diagnostics.md) | Troubleshooting, latency and private logs |
| [System discovery](docs/omarchy-architecture.md) | How the assistant reads the installed desktop's capabilities |
| [Security](SECURITY.md) | Data sharing, execution boundaries, private disclosure |
| [Contributing](CONTRIBUTING.md) | Development setup, gitflow, tests and pull requests |

For bugs, [open an issue](https://github.com/menechini-ai/omarchy-brain-voice/issues/new/choose) with
your versions, reproduction steps and expected behavior; review any excerpt before attaching it.

Licensed under the [MIT License](LICENSE).
