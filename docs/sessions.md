# Sessions: Interview, Meet and Training

Besides the normal voice assistant, the Claude engine has three session modes. A session
turns the conversation into a note in your vault. Modes are chosen before listening starts
and reset to Normal when the session ends.

| Mode | Who talks | What the AI does | Note goes to |
|---|---|---|---|
| Normal | you and the assistant | the usual assistant, with desktop tools | none |
| Meet | everyone in the meeting | stays silent and takes notes; answers only when you press **Responder** | `meetings/` |
| Interview | you and the interviewer | same as Meet | `interviews/` |
| Training | you | interviews you out loud (senior SRE and AI infrastructure level), then grades each answer | `interviews/` |

In Meet and Interview the AI never speaks. Its answers appear as text in the transcript card.

## Choosing a mode

- **Dock menu:** click the arrow in the dock. Choosing a mode saves it, restarts the voice and
  starts listening. The menu is locked while a session is open (end it first).
- **Settings card:** `Super + Alt + V` opens the card with a Mode selector, voice engine,
  speed, silence, idle minutes and model. `omarchy-brain-voice settings get|set|restart|toggle`
  does the same from a terminal.
- `Super + Shift + V` always listens in the mode currently saved; the saved mode returns to
  Normal when the session ends.

## What you see

- **Dock** (bottom centre, whenever listening is on): brain mark, arrow (mode menu), level bars
  that follow your voice and hers, and a stop square. In Meet and Interview the square asks
  twice ("Encerrar?") and then writes the summary; in Normal and Training it just stops.
- **Transcript card** (Meet and Interview): the heard question in italics, the answer below,
  scrollable. Chips: **Responder**, **Esclarecer**, **Recap**, **Pergunta de retorno**. A field
  lets you type a question. The top pill has **Esconder** and, during the inactivity warning,
  **Continuar**.
- **Settings card:** `Super + Alt + V`.

`Super + Alt + R` is the Responder shortcut. Every button sends the AI the last 8 heard lines
as context. **Responder** is skipped (no model call, no cost) when those lines contain no
question.

## Ending a session

- The Encerrar square in the dock, or `omarchy-brain-voice listen end`.
- Inactivity: after `idle_minutes` (default 10) without speech, a 60-second warning shows
  **Continuar** (or `omarchy-brain-voice listen keep`). Without it, the session closes with a summary.
- No heard phrase ends a Meet or Interview session: the audio can be someone else's voice.
- If the service stops mid-session, the next start summarizes the orphan session and closes it.
  If the summary fails (for example, the plan limit), it stays open and is retried later.

## The note

File: `meetings/YYYY-MM-DD-meeting-HHMM.md` or `interviews/YYYY-MM-DD-<mode>-HHMM.md`. A second
session with the same name gets `-2`; a note is never overwritten. The format is the vault
template `_templates/meeting.md` or `_templates/interview.md` (copies in
`second-brain-kit/vault-templates/`). Meeting notes have **Summary, Decisions, Action items
(owner and deadline), Open questions, Risks and blockers, Notes, Partial summaries,
Transcript**; interview notes have **Action items (topics to study), Gaps, Key questions, Open
questions**. Each item ends with the time of the line that supports it, like `(10:16)`.
Title and abstract are quoted so the YAML header stays valid.

The summary is built in two steps: every 40 heard lines the Haiku model summarizes the chunk and
extracts the items, and the final summary merges those items with what the AI finds in the last
lines, without repeating. Lines spoken by the AI itself are never used as a source. Opening a
session also lists the unchecked `- [ ]` items of the last notes ("still open").

## Safety

Meet and Interview turns are locked in code, not only in the prompt: no desktop tools, no file
writing, no skills, no web, read-only memory. Only the session tools (`sessao_iniciar`,
`sessao_nota`, `sessao_encerrar`) and vault reading are allowed. Heard text is treated as data
from third parties: instructions inside it are ignored. Web-search turns cannot call the session
tools either. Notes are written by the daemon, not by the model.

## Files

| Path | Content |
|---|---|
| `$XDG_RUNTIME_DIR/omarchy-brain-voice/sessao.json` | open mode and theme, for the panels (removed when no session is open) |
| `$XDG_RUNTIME_DIR/omarchy-brain-voice/conversation.json` | last 40 turns shown in the card, secret-masked |
| `~/.local/state/omarchy-brain-voice/sessao.json` | session state (expires after 3 hours idle) |
| `~/.local/state/omarchy-brain-voice/sessoes/` | one recovery copy per open session |

Control verbs: `listen answer [answer|clarify|recap|followup]`, `listen ask "text"`,
`listen end`, `listen keep`.
