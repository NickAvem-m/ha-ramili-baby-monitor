"""Stable camera keys shared by configuration, pairing and alert routing."""

MODELS = ("RV100", "VRC400")
# Preserve original keys, URLs and grants. Removing one never renumbers another.
SLOTS = (*MODELS, "RV100_2", "VRC400_2")


def model_for(slot: str) -> str:
    """Return the physical model only for a recognised camera key."""
    if slot not in SLOTS:
        raise ValueError("wrong_profile")
    return slot.partition("_")[0]
