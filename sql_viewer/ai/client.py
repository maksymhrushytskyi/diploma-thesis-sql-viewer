"""Thin wrapper around the LLM provider.

The rest of the app only depends on ``LLMClient.chat``; swapping g4f for an
official API means changing this one file.
"""

import logging

from sql_viewer.config import AI_MODEL

log = logging.getLogger(__name__)


class AIError(RuntimeError):
    """The language model could not produce a usable answer."""


class LLMClient:
    def __init__(self, model: str = AI_MODEL):
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from g4f.client import Client
            except ImportError as error:
                raise AIError("The 'g4f' package is not installed.") from error
            self._client = Client()
        return self._client

    def chat(self, system: str, user: str) -> str:
        try:
            response = self._get_client().chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                web_search=False,
            )
        except AIError:
            raise
        except Exception as error:  # provider errors come in many shapes
            log.exception("LLM request failed")
            raise AIError(f"LLM request failed: {error}") from error

        choices = getattr(response, "choices", None)
        content = choices[0].message.content if choices else None
        if not content or not content.strip():
            raise AIError("The LLM returned an empty response.")
        return content.strip()
