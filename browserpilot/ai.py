"""The one place that talks to an AI.

BrowserPilot never calls Groq or Gemini itself. It asks Sentinel, our AI gateway, for the name
"see". Sentinel picks a model that can read pictures and switches to a backup if needed:
https://github.com/suyogkadam1996/sentinel-llm-gateway

Our code needs exact fields, not free text. So we ask for JSON, check it with a Pydantic model,
and give the AI one chance to correct itself. After that we stop. We never continue with a guess.
"""

import base64
import json
import os
import time
from collections.abc import Callable
from typing import TypeVar

import openai
from pydantic import BaseModel, ValidationError

Shape = TypeVar("Shape", bound=BaseModel)

# (instructions, text, picture, shape) -> an object of that shape
Ask = Callable[[str, str, bytes, type[BaseModel]], BaseModel]

LONGEST_WAIT = 65  # seconds; free plans count their limits per minute


class AIUnavailable(Exception):
    """No usable answer: Sentinel is off, every AI failed, or the answer had the wrong shape."""


class BadAnswer(AIUnavailable):
    """The AI did answer, but twice in a wrong shape. That is the AI's own mistake."""


def connect() -> Ask:
    """Get ready to ask Sentinel. The address and key come from .env."""
    url, key = os.environ.get("SENTINEL_URL"), os.environ.get("SENTINEL_API_KEY")
    if not url or not key:
        raise AIUnavailable("Sentinel is not set up. Run:  bash scripts/start_sentinel.sh")
    # max_retries=0: Sentinel already tries the backup models.
    client = openai.OpenAI(base_url=url, api_key=key, timeout=90, max_retries=0)
    return lambda *question: ask_about_picture(client, *question)


def ask_about_picture(client, instructions: str, text: str, picture: bytes, shape: type[Shape]) -> Shape:
    image = "data:image/png;base64," + base64.b64encode(picture).decode()
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": [{"type": "text", "text": text},
                                     {"type": "image_url", "image_url": {"url": image}}]},
    ]
    problem = ""
    for _ in range(2):
        answer = _send(client, messages)
        try:
            return shape.model_validate(json.loads(answer))
        except json.JSONDecodeError:
            problem = "it was not valid JSON"
        except ValidationError as error:
            problem = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'answer'}: {e['msg']}" for e in error.errors())
        messages += [
            {"role": "assistant", "content": answer},
            {"role": "user", "content": f"Problem with your answer: {problem}. Send the corrected JSON only."},
        ]
    raise BadAnswer(f"The AI's answer was not usable twice ({problem}).")


def _send(client, messages: list[dict], waits: int = 3) -> str:
    """One question. When every model is over its limit for this minute, wait and ask again."""
    try:
        response = client.chat.completions.create(
            model="see", messages=messages, response_format={"type": "json_object"}, temperature=0,
            # The text is our own, so Sentinel's attack detector (few free calls) is skipped.
            # It can't look into pictures anyway. Sentinel's fixed rules always run.
            extra_headers={"x-sentinel-attack-check": "skip"},
        )
    except openai.AuthenticationError as error:
        raise AIUnavailable("Sentinel does not know our key. Check .env.") from error
    except openai.APIConnectionError as error:  # also covers "took too long"
        raise AIUnavailable("Can't reach Sentinel. Is it running?") from error
    except openai.APIStatusError as error:
        wait = float(error.response.headers.get("retry-after", 0))
        if error.status_code == 503 and waits and 0 < wait <= LONGEST_WAIT:
            time.sleep(wait + 1)
            return _send(client, messages, waits - 1)
        raise AIUnavailable(f"Sentinel could not answer: {error.message}") from error
    return response.choices[0].message.content or ""
