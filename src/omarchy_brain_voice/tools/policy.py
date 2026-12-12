"""The policy gate: what the model may do, and what waits for a spoken "confirm".

Every tool call passes through `Policy` before it runs. Kept apart from the
tools themselves so the safety-critical part is small and easy to read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..config import Config


class Denied(Exception):
    """The policy refused an action outright."""


class NeedsConfirmation(Exception):
    """The action is allowed, but only after the user says so out loud."""

    def __init__(self, description: str):
        super().__init__(description)
        self.description = description


@dataclass
class Policy:
    config: Config

    def check(self, description: str) -> None:
        for pattern in self.config.deny_patterns:
            if re.search(pattern, description, re.IGNORECASE):
                raise Denied(f"blocked by deny rule /{pattern}/")
        for pattern in self.config.confirm_patterns:
            if re.search(pattern, description, re.IGNORECASE):
                raise NeedsConfirmation(description)


@dataclass
class Result:
    ok: bool
    output: str

    def as_tool_result(self) -> str:
        if self.ok:
            return self.output or "done"
        return f"ERROR: {self.output}"


@dataclass(frozen=True)
class PendingCall:
    """A gated action, waiting for the user to say "confirm".

    The description is captured when the action is held, not rebuilt when it is
    released. The policy gate, the words the user confirmed and the transcript
    then all name the same string: a formatter that changed in between could
    otherwise release something other than what was asked for.
    """

    name: str
    args: dict
    description: str
