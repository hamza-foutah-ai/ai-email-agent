"""LLM access. ClaudeLLM uses the Anthropic API; without an API key the agent
falls back to rule-based triage and template replies (demo mode)."""
import json
import os
import re


class ClaudeLLM:
    def __init__(self, model: str | None = None, max_tokens: int = 700):
        import anthropic

        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
        self.max_tokens = max_tokens

    def complete(self, system: str, user: str) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in response.content if b.type == "text")


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (tolerates ```json fences)."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("no JSON object in model output")
    return json.loads(match.group(0))


def get_llm():
    return ClaudeLLM() if os.getenv("ANTHROPIC_API_KEY") else None
