
import re

from decimal import Decimal, InvalidOperation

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

    # Normalize rupee symbol to the accepted "rs" format
    normalized = normalized.replace("\u20b9", "rs ")
    normalized = re.sub(r"\s+", " ", normalized).strip()

    try:
        amount_decimal = Decimal(str(total))

        if not amount_decimal.is_finite() or amount_decimal <= 0:
            return False

        amount = format(
            amount_decimal.quantize(Decimal("0.01")),
            "f"
        ).rstrip("0").rstrip(".")

        accepted_phrases = {
            f"approve rs {amount}",
            f"i approve rs {amount}",
        }

        return normalized in accepted_phrases

    except (InvalidOperation, ValueError):
        return False