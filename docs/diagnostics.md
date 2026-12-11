# Diagnostics and reliability

Persistent logs and history live under `~/.local/state/omarchy-brain-voice/` by default
(`$XDG_STATE_HOME/omarchy-brain-voice` when set). Keep them out of Git and review
[the security policy](../SECURITY.md) before sharing any evidence.

| File | Purpose |
|---|---|
| `session.log` | Human-readable actions, failures, usage and timing |
| `tasks/TASK_ID/worker-trace.jsonl` | Worker model-request timing and failures |
| `tasks/TASK_ID/workspace/.oma-logs/` | Command stdout and stderr |

Task paths in this table assume the default root; `[tasks] root` can change it.
Session state is `sessao.json` in the state directory, with one recovery copy per open session in
`sessoes/` (see [Sessions](sessions.md)). Control sockets, the panels' `state.json`, `level`,
`conversation.json` and `sessao.json` live under
`$XDG_RUNTIME_DIR/omarchy-brain-voice`. Without `XDG_RUNTIME_DIR`, the application uses
`run/` inside its persistent state directory. These paths are defined in
[`config.py`](../src/omarchy_brain_voice/config.py).

Worker trace logs rotate at 8 MiB with three backups.
`session.log` is not automatically rotated; manage
its retention locally. Automatic credential redaction does not
make transcripts or page contents suitable for public upload. Individual session
reviews are deliberately kept out of the public documentation.

## Clipboard and worker recovery

Recognized Xwayland browsers use exact UTF-8 paste rather than the virtual-keyboard
text path. Plain-text clipboard data is restored, newer user copies are preserved,
and rich/binary clipboard contents are not overwritten. Verify the resulting field
before submitting it. Automated clipboard and targeting regressions live in
`tests/test_page_text.py` and `tests/test_web.py`.

A background task marked `running` may be installing dependencies or awaiting a
model response. Inspect its phase and command receipts. A `blocked` task may already
have useful artifacts. Inspect them before resuming, and do not claim completion
until the task's acceptance checks have run. See [task workers](task-workers.md).
