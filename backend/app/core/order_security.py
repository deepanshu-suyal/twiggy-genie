
import secrets
import hashlib
import json


def generate_confirmation_id() -> str:
    """Generate a secure random confirmation ID."""
    return secrets.token_urlsafe(32)


def hash_confirmation_id(confirmation_id: str) -> str:
    """Hash confirmation ID before storing it."""
    return hashlib.sha256(
        confirmation_id.encode("utf-8")
    ).hexdigest()


def generate_cart_fingerprint(cart_items) -> str:
    """
    Generate a stable fingerprint from cart contents.

    Each item contains dish_id and quantity.
    """

    cart_data = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity
            }
            for item in cart_items
        ],
        key=lambda item: item["dish_id"]
    )

    serialized_data = json.dumps(
        cart_data,
        sort_keys=True
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()
