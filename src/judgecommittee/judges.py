"""What we know about the 32 judges from their names: family, size and kind."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Judges from the same maker, or fine-tuned under the same name.
FAMILIES = {
    "gpt": "GPT",
    "llama": "Llama 2",
    "mistral": "Mistral",
    "qwen": "Qwen",
    "tulu": "Tulu 2",
    "vicuna": "Vicuna",
    "wizardLM": "WizardLM",
    "yi": "Yi",
    "zephyr": "Zephyr",
}
LENGTH = "answer length"  # not an LLM: it votes for the longer answer
# Models that were only trained to continue text. All others were also trained to follow
# instructions.
BASE = re.compile(r"(llama-2|qwen|yi)-\d+b|mistral-(7b|8x7b)")


@dataclass(frozen=True)
class Judge:
    """One judge. `size` is in billions of parameters and 0 if it is not public."""

    name: str
    family: str
    size: int
    kind: str  # "base", "chat", "closed" or "rule"


def describe(name: str) -> Judge:
    """Read family, size and kind from a name such as 'qwen-72b-chat'."""
    if name == LENGTH:
        return Judge(name, "No LLM", 0, "rule")
    family = next((FAMILIES[key] for key in FAMILIES if name.startswith(key)), "Other")
    if family == "GPT":
        return Judge(name, family, 0, "closed")
    mixture = re.search(r"(\d+)x(\d+)b", name)
    single = re.search(r"-(\d+)b", name)
    size = int(single[1]) if single else 0
    if mixture:  # "8x7b" means 8 experts of 7 billion parameters
        size = int(mixture[1]) * int(mixture[2])
    return Judge(name, family, size, "base" if BASE.fullmatch(name) else "chat")
