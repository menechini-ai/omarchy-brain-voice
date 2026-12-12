"""The mouth: how the assistant tells you what it heard and did.

Three channels, all optional and all cheap:
  * a notification (Omarchy's shell renders these)
  * a state file, so a bar widget can show a live listening indicator
  * text to speech, if piper or espeak-ng is around
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import threading
import time

from .config import Config, LEVEL_FILE, LOG_FILE, STATE_DIR, STATE_FILE, RUNTIME_DIR

CONVERSATION_FILE = RUNTIME_DIR / "conversation.json"
CONVERSATION_MAX_TURNS = 40
CONVERSATION_MAX_CHARS = 1200
from .security import redact_text

ICONS = {
    "idle": "󰍬",
    "listening": "󰍬",
    "thinking": "󱚟",
    "acting": "󱐋",
    "confirm": "󰀦",
    "error": "󰍭",
}


_STATE_LOCK = threading.Lock()
_CONVERSATION_LOCK = threading.Lock()
_CONVERSATION: list[dict] = []
_STREAMING: dict | None = None  # the assistant turn being written (the answer is still arriving)


class Feedback:
    def __init__(self, config: Config):
        self.config = config
        RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        self._level_at = 0.0

    # -- bar state ----------------------------------------------------------
    def state(self, status: str, text: str = "") -> None:
        """Write the current status where a bar widget can poll it."""
        payload = {
            "status": status,
            "icon": ICONS.get(status, ICONS["idle"]),
            "text": text,
            "class": status,
            "updated": time.time(),
        }
        # The claude engine writes state from several threads: serialize, and never
        # let a failed status write take down the thread that is recording.
        with _STATE_LOCK:
            try:
                tmp = STATE_FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps(payload))
                tmp.replace(STATE_FILE)
            except OSError:
                pass

    def conversation(self, role: str, text: str) -> None:
        """Publish the last few turns (user / assistant) for the transcript panel.

        Runtime-only (tmpfs, owner-only directory), bounded, and passed through
        the same secret masking as the log. Never takes the caller down.
        """
        # Uma linha por linha original (listas do painel), sem espaços repetidos.
        text = redact_text("\n".join(" ".join(l.split()) for l in (text or "").splitlines() if l.strip()))[:CONVERSATION_MAX_CHARS]
        if not text:
            return
        global _STREAMING
        with _CONVERSATION_LOCK:
            if role == "assistant" and _STREAMING is not None:
                _STREAMING["text"] = text  # the final answer takes the place of the one being streamed
                _STREAMING = None
            else:
                _CONVERSATION.append({"role": role, "text": text, "at": time.time()})
                del _CONVERSATION[:-CONVERSATION_MAX_TURNS]
            self._publish_conversation()

    def conversation_stream(self, text: str) -> None:
        """The answer so far: one assistant turn that grows until `conversation` or `stream_end`."""
        text = redact_text("\n".join(" ".join(l.split()) for l in (text or "").splitlines() if l.strip()))[:CONVERSATION_MAX_CHARS]
        if not text:
            return
        global _STREAMING
        with _CONVERSATION_LOCK:
            if _STREAMING is None:
                _STREAMING = {"role": "assistant", "text": text, "at": time.time()}
                _CONVERSATION.append(_STREAMING)
                del _CONVERSATION[:-CONVERSATION_MAX_TURNS]
            else:
                _STREAMING["text"] = text
            self._publish_conversation()

    def stream_end(self) -> None:
        """Drop a streamed turn that was never replaced by a final answer (an empty or silent reply)."""
        global _STREAMING
        with _CONVERSATION_LOCK:
            if _STREAMING is None:
                return
            if _STREAMING in _CONVERSATION:
                _CONVERSATION.remove(_STREAMING)
            _STREAMING = None
            self._publish_conversation()

    @staticmethod
    def _publish_conversation() -> None:
        payload = {"turns": list(_CONVERSATION), "updated": time.time()}
        try:
            tmp = CONVERSATION_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload))
            tmp.replace(CONVERSATION_FILE)
        except OSError:
            pass

    def clear_conversation(self) -> None:
        """Empty the transcript panel's turns (a fresh start). Never takes the caller down."""
        with _CONVERSATION_LOCK:
            _CONVERSATION.clear()
            try:
                tmp = CONVERSATION_FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps({"turns": [], "updated": time.time()}))
                tmp.replace(CONVERSATION_FILE)
            except OSError:
                pass

    def level(self, value: float, voice: float = 0.0) -> None:
        """Publish the two loudnesses the orb draws: yours, then hers.

        Written as two space-separated floats, "0.612 0.000". The order is not
        arbitrary — `parseFloat` stops at the space, so anything written against
        the old single-float format keeps reading the microphone level exactly
        as before and simply never learns about the second channel.

        Both are needed because the conversation is half duplex. The microphone
        gate pins `value` to zero for the whole of every reply, so an orb with
        only the first number goes dead still precisely while she is talking —
        the moment it should be most alive.

        Capped at 20 Hz. Frames arrive at 10 Hz today, but the cap means a
        smaller frame size later cannot turn this into a write storm.
        """
        now = time.monotonic()
        if now - self._level_at < 0.05:
            return
        self._level_at = now
        try:
            tmp = LEVEL_FILE.with_suffix(".tmp")
            tmp.write_text(f"{max(0.0, min(1.0, value)):.3f} "
                           f"{max(0.0, min(1.0, voice)):.3f}")
            tmp.replace(LEVEL_FILE)
        except OSError:
            pass

    # -- user-visible -------------------------------------------------------
    def notify(self, title: str, body: str = "", urgency: str = "low") -> bool:
        if not self.config.notify or not shutil.which("notify-send"):
            return False
        result = subprocess.run(
            ["notify-send", "-a", "OMA", "-u", urgency, "--", title, body],
            capture_output=True,
        )
        return result.returncode == 0

    def speak(self, text: str) -> None:
        if not self.config.speak or not text:
            return
        threading.Thread(target=self._speak_now, args=(text,), daemon=True).start()

    def _speak_now(self, text: str) -> None:
        if self.config.tts_command:
            cmd = shlex.split(self.config.tts_command)
            subprocess.run([*cmd, "--", text], capture_output=True)
            return
        if shutil.which("piper") and shutil.which("aplay"):
            piper = subprocess.Popen(
                ["piper", "--output-raw"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            assert piper.stdin is not None
            aplay = subprocess.Popen(
                ["aplay", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"],
                stdin=piper.stdout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                piper.stdin.write(text.encode())
                piper.stdin.close()
            except BrokenPipeError:
                pass
            aplay.wait()
            piper.wait()
            return
        if shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-s", "165", "--", text], capture_output=True)

    # -- log ----------------------------------------------------------------
    def log(self, line: str) -> None:
        line = redact_text(line)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(LOG_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as fh:
            os.fchmod(fh.fileno(), 0o600)
            fh.write(f"{stamp}  {line}\n")
        if self.config.verbose:
            print(f"  {line}", flush=True)
