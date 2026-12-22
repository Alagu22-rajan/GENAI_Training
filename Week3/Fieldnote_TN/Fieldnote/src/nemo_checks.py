"""NVIDIA NeMo input and output rails. No extra language model calls."""

from functools import lru_cache
from pathlib import Path
from threading import Lock
from nemoguardrails import Guardrails, RailsConfig
from nemoguardrails.rails.llm.options import RailStatus, RailType

_lock = Lock()


@lru_cache(maxsize=1)
def engine():
    folder = Path(__file__).resolve().parents[1] / "config"
    return Guardrails(
        RailsConfig.from_path(str(folder / "config.yml")), require_iorails=True
    )


def allowed(question, answer=None):
    messages = [{"role": "user", "content": question}]
    stage = RailType.INPUT
    if answer is not None:
        messages.append({"role": "assistant", "content": answer})
        stage = RailType.OUTPUT
    with _lock:
        result = engine().check(messages=messages, rail_types=[stage])
    return result.status == RailStatus.PASSED
