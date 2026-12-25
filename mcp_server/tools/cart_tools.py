
import json
import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session
from mcp.server.mcpserver import Context

from app.database.session import engine
from app.services.cart_service import (
    add_item_to_cart,
    view_cart as get_user_cart,
    clear_cart as clear_user_cart,
)

from mcp_server.auth import get_authenticated_user

logger = logging.getLogger(__name__)


def register_cart_tools(mcp):

    @mcp.tool()
    def add_to_cart(
        dish_id: str,
        quantity: int,
        ctx: Context
    ) -> str:
        """Add a dish to the authenticated user's cart."""

        if quantity <= 0:
            return json.dumps({
                "success": False,
                "error": "Quantity must be greater than zero"
            })

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:
                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                cart = add_item_to_cart(
                    db=db,
                    user=user,
                    dish_id=dish_id,
                    quantity=quantity
                )

                result = {
                    "success": True,
                    "cart_id": str(cart.id),
                    "status": cart.status,
                    "items": [
                        {
                            "dish_id": item.dish_id,
                            "dish_name": item.dish.name,
                            "quantity": item.quantity,
                            "unit_price": float(item.dish.price),
                            "item_total": float(
                                item.dish.price * item.quantity
                            )
                        }
                        for item in cart.items
                    ],
                    "subtotal": float(
                        sum(
                            item.dish.price * item.quantity
                            for item in cart.items
                        )
                    )
                }

            return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Unexpected error in add_to_cart")
            return json.dumps({
                "success": False,
                "error": "An unexpected server error occurred."
            })

    @mcp.tool()
    def view_cart(ctx: Context) -> str:
        """View the authenticated user's active shopping cart."""

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:
                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                cart = get_user_cart(db=db, user=user)

                items = [
                    {
                        "dish_id": item.dish_id,
                        "dish_name": item.dish.name,
                        "quantity": item.quantity,
                        "unit_price": float(item.dish.price),
                        "item_total": float(
                            item.dish.price * item.quantity
                        )
                    }
                    for item in cart.items
                ]

                result = {
                    "cart_id": str(cart.id),
                    "status": cart.status,
                    "items": items,
                    "subtotal": float(
                        sum(
                            item.dish.price * item.quantity
                            for item in cart.items
                        )
                    )
                }

            return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Unexpected error in view_cart")
            return json.dumps({
                "success": False,
                "error": "An unexpected server error occurred."
            })

    @mcp.tool()
    def clear_cart(ctx: Context) -> str:
        """Remove all items from the authenticated user's active cart."""

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:
                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                cart = clear_user_cart(
                    db=db,
                    user=user
                )

                if cart is None:
                    result = {
                        "success": True,
                        "message": "Your cart is already empty.",
                        "items": [],
                        "subtotal": 0
                    }
                else:
                    result = {
                        "success": True,
                        "message": "Your cart has been cleared successfully.",
                        "cart_id": str(cart.id),
                        "status": cart.status,
                        "items": [],
                        "subtotal": 0
                    }

            return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Unexpected error in clear_cart")
            return json.dumps({
                "success": False,
                "error": "An unexpected server error occurred."
            })
