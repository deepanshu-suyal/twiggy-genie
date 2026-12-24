
import re


APPROVAL_PHRASES = {
    "yes",
    "yes, proceed",
    "yes, place the order",
    "confirm",
    "confirm order",
    "place the order",
    "i approve",
    "i approve the order"
}

REJECTION_PHRASES = {
    "no",
    "cancel",
    "cancel the order",
    "do not place the order",
    "don't place the order",
    "stop"
}


def normalize_message(message: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        message.strip().lower()
    ).rstrip(".! ")


def is_explicit_approval(message: str) -> bool:
    return normalize_message(message) in APPROVAL_PHRASES


def is_explicit_rejection(message: str) -> bool:
    return normalize_message(message) in REJECTION_PHRASES



def is_high_value_approval(message: str, total: float) -> bool:
    normalized = normalize_message(message)

    amount = f"{total:.2f}".rstrip("0").rstrip(".")

    accepted_phrases = {
        f"approve ₹{amount}",
        f"approve rs {amount}",
        f"i approve ₹{amount}",
        f"i approve rs {amount}",
        f"confirm ₹{amount}",
    }

    return normalized in accepted_phrases