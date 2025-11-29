# backend/llm_client.py

import os
from typing import List, Dict, Optional

from groq import Groq


# Reads GROQ_API_KEY from environment
client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
)


class LLMClient:
    """
    Thin wrapper around the Groq Chat Completions API.
    All model calls go through this class.
    """

    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        # You can change to another Groq model if you like
        # e.g. "llama3-70b-8192"
        self.model = model

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.3) -> str:
        """
        Generic chat call. Returns response text.
        """
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            # Graceful degradation
            return f"[LLM ERROR] {e}"


def build_messages(
    system_prompt: str,
    user_prompt: str,
    extra: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    Helper to build messages in OpenAI-style format,
    which is also what Groq uses.
    """
    msgs: List[Dict[str, str]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    if extra:
        msgs.append({"role": "user", "content": extra})
    return msgs
