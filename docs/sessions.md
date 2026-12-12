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
  starts listening. With a session open, picking another mode ends it (the summary is saved) and starts listening in the new mode; picking the current mode does nothing.
- **Settings card:** `Super + Alt + V` opens the card with voice engine, speed, silence,
  idle minutes and model. The mode is not there: it is chosen only in the dock.
  `omarchy-brain-voice settings get|set|restart|toggle`
  does the same from a terminal.
- `Super + Shift + V` always listens in the mode currently saved; the saved mode returns to
  Normal when the session ends.

## Continuous audio

In Meet and Interview the microphone is cut into short pieces: an utterance ends after 0.8 s of
silence, or after 20 s even without a pause (a call or a video that never stops talking). Each
piece appears in the transcript as soon as it is dictated, so the **Responder** button always sees
recent lines. Outside sessions the normal limits apply (`silence`, 1.6 s by default, and 120 s).

## What you see

- **Dock** (bottom centre, whenever listening is on): brain mark, arrow (mode menu), level bars
  that follow your voice and hers, and a stop square. In Meet and Interview the square asks
  twice ("Encerrar?") and then writes the summary; in Normal and Training it just stops.
- **Two panels** (Meet and Interview): **Transcrição** on the left lists only what was heard and
  follows new lines; **Resposta** on the right shows only the latest answer, in larger text with
  the key words in bold. Under the answer: the chips **Responder**, **Esclarecer**, **Recap**,
  **Pergunta de retorno** and a field to type a question. The top pill has **Esconder** and,
  during the inactivity warning, **Continuar**. Training and Normal keep the single-column card.
- **Moving the panel:** drag it by the top strip (the line with the mode name). The position is
  saved in `~/.local/state/omarchy-brain-voice/panel-pos` and restored next time; double click
  the strip to put it back in the corner. The panel never leaves the screen. The dock is fixed.
- **Settings card:** `Super + Alt + V`.

![Interview mode: transcript on the left, answer on the right](images/interview-panels.png)

![The dock, and its mode menu](images/dock.png) ![The dock mode menu](images/dock-menu.png)

`Super + Alt + R` is the Responder shortcut. Every button sends the AI the last 8 heard lines
as context. **Responder** is skipped (no model call, no cost) when those lines contain no
question.

## Streaming answers

The answer is read as the model writes it (`claude -p --output-format stream-json`, the same plan login
and the same usage accounting). The transcript panel shows the text growing, and outside Meet,
Interview and lessons the first whole sentence is spoken while the rest is still arriving, so the
first sound comes about 1 to 2 s after the question instead of after the full answer. Lessons are
excluded because their English passages (between « ») must be spoken whole. Turn it off with
`stream_speech = false` in `[claude]`.

## Short, speakable answers

**Responder** and a typed question ask for an answer you can say out loud: the direct answer in
one or two sentences, then at most three short bullets, key words in **bold**, sentences of about
15 words or less, no opener such as "Claro", no code block unless the question asks for code, and
roughly 20 to 45 seconds of speech, in the language of the question. **Esclarecer**, **Recap** and
**Pergunta de retorno** keep their own formats. The format lives in `FORMATO_FALAVEL` in
`src/omarchy_brain_voice/sessao.py`.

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
`listen end`, `listen keep`. In normal mode (no session), `listen clear` empties the panel and starts Claude's context over; the panel's trash-can button runs it.
