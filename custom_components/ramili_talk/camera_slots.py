"""Stable camera keys shared by configuration, pairing and alert routing."""

import re

MODELS = ("RV100", "VRC400")
# Keep the original URL and registry references for every existing camera.
_SLOT = re.compile(r"(?:RV100|VRC400)(?:_(?:[2-9]|[1-9][0-9]+))?")


def valid_slot(slot):
    return isinstance(slot, str) and _SLOT.fullmatch(slot) is not None


def model_for(slot: str) -> str:
    """Return the physical model only for a recognised camera key."""
    if not valid_slot(slot):
        raise ValueError("wrong_profile")
    return slot.partition("_")[0]


def slot_label(slot: str) -> str:
    return slot.replace("_", " №", 1)


def next_slot(model, used):
    """Allocate a new slot without renumbering existing monitors."""
    if model not in MODELS:
        raise ValueError("wrong_profile")
    index = max((int(key.partition("_")[2] or 1) for key in used
                 if model_for(key) == model), default=0) + 1
    return model if index == 1 else f"{model}_{index}"
