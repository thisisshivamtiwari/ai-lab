"""A Chronos-3 ``Translator`` that uses Claude Code (``claude -p``) instead of Amazon Bedrock.

chronos-forecasting 3.0.0 ships only ``BedrockTranslator`` (AWS credentials). ``Translator`` is an abstract class
with one method, ``_complete(system, user, tool)``, that must return the arguments of the LLM's call to the
translation tool. Claude Code has no caller-defined tools in ``-p`` mode, so we put the tool's JSON schema in the
prompt and ask for the JSON object only.
"""
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
from typing import Any

from chronos.chronos3.text import TranslationError, Translator

FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.S)


class ClaudeCodeTranslator(Translator):
    def __init__(self, model: str = "claude-sonnet-5-5", timeout: int = 300, **kwargs):
        super().__init__(**kwargs)
        self.model = model
        self.timeout = timeout
        self.calls: list[dict[str, Any]] = []

    def _complete(self, system: Sequence[str], user: str, tool: Mapping[str, Any]) -> dict[str, Any]:
        instructions = (
            f"\n\nYou cannot call tools here. Instead, reply with ONLY the JSON object you would pass as the input of "
            f"the tool `{tool['name']}` ({tool['description']}), valid against this JSON schema, no prose, no code "
            f"fence:\n{json.dumps(tool['input_schema'])}"
        )
        cmd = [
            "claude", "-p", user, "--model", self.model, "--output-format", "json", "--tools", "",
            "--system-prompt", "\n\n".join(system) + instructions,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            raise TranslationError(f"claude -p timed out after {self.timeout} s") from e
        if proc.returncode != 0:
            raise TranslationError(f"claude -p failed rc={proc.returncode}: {proc.stderr[-300:]}")
        try:
            envelope = json.loads(proc.stdout)
            text = envelope["result"]
            self.calls.append({"model": self.model, "cost_usd": envelope.get("total_cost_usd"),
                               "duration_ms": envelope.get("duration_ms"), "turns": envelope.get("num_turns")})
        except (json.JSONDecodeError, KeyError) as e:
            raise TranslationError(f"unexpected claude output: {proc.stdout[:200]!r}") from e
        text = FENCE.sub("", text.strip())
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise TranslationError(f"reply is not JSON: {text[:200]!r}") from e
