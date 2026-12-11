import os, json, re
from abc import ABC, abstractmethod
from dotenv import load_dotenv
load_dotenv()

class LLMClient(ABC):
    @abstractmethod
    def chat(self, system: str, messages: list[dict]) -> str:
        ...

    def chat_json(self, system: str, messages: list[dict]) -> dict:
        """Ask the LLM and safely parse a JSON answer."""
        text = self.chat(system, messages)
        match = re.search(r"\{.*\}", text, re.DOTALL)
        try:
            return json.loads(match.group(0)) if match else {}
        except json.JSONDecodeError:
            return {}


class OllamaClient(LLMClient):
    def __init__(self, model="qwen2.5:1.5b", host="http://localhost:11434"):
        self.model, self.host = model, host

    def chat(self, system, messages):
        import requests
        r = requests.post(
            f"{self.host}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "options": {"temperature": 0},
                "messages": [{"role": "system", "content": system}, *messages],
            },
            timeout=120,
        )
        r.raise_for_status()
        return r.json()["message"]["content"]


class ClaudeClient(LLMClient):
    def __init__(self, model="claude-haiku-5-5"):
        import anthropic
        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model

    def chat(self, system, messages):
        r = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            system=system,
            messages=messages,
        )
        return r.content[0].text


def get_llm() -> LLMClient:
    if os.getenv("LLM_PROVIDER", "ollama") == "claude":
        return ClaudeClient()
    return OllamaClient()