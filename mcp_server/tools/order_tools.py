
import json
from uuid import UUID

import os
import hmac
from sqlalchemy.orm import Session
from mcp.server.mcpserver import Context
from fastapi import HTTPException
from decimal import Decimal

from app.database.session import engine

from app.services.order_service import (
    preview_order as create_order_preview,
    place_order as create_order,
    track_order as get_order_status,
    cancel_order as cancel_existing_order,
    advance_order_status as advance_existing_order,
    record_user_approval,
    record_high_value_approval
)

from app.models.order_confirmation import OrderConfirmation
from app.core.order_security import hash_confirmation_id

from mcp_server.auth import get_authenticated_user
from dotenv import load_dotenv

load_dotenv()


def register_order_tools(mcp):

    # -----------------------------------------
    # TOOL 1: PREVIEW ORDER
    # -----------------------------------------

    @mcp.tool()
    def preview_order(ctx: Context) -> str:
        """Preview the authenticated user's order."""

        try:
            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:
                user = get_authenticated_user(db, authorization)

                preview = create_order_preview(db=db, user=user)

                result = {
                    "restaurant_id": preview["restaurant_id"],
                    "restaurant_name": preview["restaurant_name"],
                    "items": [
                        {
                            "dish_id": item["dish_id"],
                            "dish_name": item["dish_name"],
                            "quantity": item["quantity"],
                            "unit_price": float(item["unit_price"]),
                            "subtotal": float(item["subtotal"])
                        }
                        for item in preview["items"]
                    ],
                    "total_amount": float(preview["total_amount"]),
                    "delivery_address": preview["delivery_address"],
                    "confirmation_id": preview["confirmation_id"],
                    "expires_at": preview["expires_at"].isoformat(),
                    "additional_confirmation_required":
                        preview["total_amount"] > 2000
                }

                return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({"success": False, "error": exc.detail})

    # -----------------------------------------
    # TOOL 2: PLACE ORDER
    # -----------------------------------------

    
    @mcp.tool()
    def place_order(
        confirmation_id: str,
        user_approved: bool,
        high_value_approved: bool,
        ctx: Context
    ) -> str:
        """Place an order after trusted application authorization and user approval."""

        # Step 1: Verify trusted application
        expected_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
        provided_secret = (ctx.headers or {}).get(
            "x-twiggy-app-secret"
        )

        if (
            not expected_secret
            or not provided_secret
            or not hmac.compare_digest(
                expected_secret,
                provided_secret
            )
        ):
            return json.dumps({
                "success": False,
                "error": "Trusted application authorization required."
            })

        # Step 2: Verify user approval
        if user_approved is not True:
            return json.dumps({
                "success": False,
                "error": "User approval is required."
            })

        try:
            authorization = (ctx.headers or {}).get(
                "authorization"
            )

            with Session(engine) as db:

                # Step 3: Authenticate user
                user = get_authenticated_user(
                    db,
                    authorization
                )

                # Step 4: Verify confirmation belongs to user
                confirmation = (
                    db.query(OrderConfirmation)
                    .filter(
                        OrderConfirmation.confirmation_hash
                        == hash_confirmation_id(confirmation_id),
                        OrderConfirmation.user_id == user.id
                    )
                    .first()
                )

                if not confirmation:
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid confirmation ID"
                    )

                # Step 5: Require second approval above ₹2000
                if (
                    confirmation.total_amount > 2000
                    and high_value_approved is not True
                ):
                    return json.dumps({
                        "success": False,
                        "additional_confirmation_required": True,
                        "error": (
                            "Additional approval required "
                            "for orders above ₹2000."
                        )
                    }, ensure_ascii=False)

                # Step 6: Backend validates preview, expiry,
                # cart fingerprint and single-use confirmation.
                order = create_order(
                    db=db,
                    user=user,
                    confirmation_id=confirmation_id
                )

                return json.dumps({
                    "success": True,
                    "order_id": str(order.id),
                    "restaurant_id": str(order.restaurant_id),
                    "status": order.status,
                    "total_amount": float(order.total_amount),
                    "delivery_address": order.delivery_address,
                    "message": "Order placed successfully."
                }, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)

    # -----------------------------------------
    # TOOL 3: TRACK ORDER
    # -----------------------------------------

    @mcp.tool()
    def track_order(order_id: str, ctx: Context) -> str:
        """Track an order belonging to the authenticated user."""

        try:
            parsed_order_id = UUID(order_id)
            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:
                user = get_authenticated_user(db, authorization)

                order = get_order_status(
                    db=db,
                    user=user,
                    order_id=parsed_order_id
                )

                return json.dumps({
                    "success": True,
                    "order_id": str(order.id),
                    "restaurant_id": str(order.restaurant_id),
                    "status": order.status,
                    "total_amount": float(order.total_amount),
                    "delivery_address": order.delivery_address
                }, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({"success": False, "error": exc.detail})

        except ValueError:
            return json.dumps({
                "success": False,
                "error": "Invalid order ID format."
            })

    # -----------------------------------------
    # TOOL 4: CANCEL ORDER
    # -----------------------------------------

    @mcp.tool()
    def cancel_order(order_id: str, ctx: Context) -> str:
        """Cancel an eligible order."""

        try:
            parsed_order_id = UUID(order_id)
            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:
                user = get_authenticated_user(db, authorization)

                order = cancel_existing_order(
                    db=db,
                    user=user,
                    order_id=parsed_order_id
                )

                return json.dumps({
                    "success": True,
                    "order_id": str(order.id),
                    "status": order.status,
                    "message": "Order cancelled successfully."
                })

        except HTTPException as exc:
            return json.dumps({"success": False, "error": exc.detail})

        except ValueError:
            return json.dumps({
                "success": False,
                "error": "Invalid order ID format."
            })

    # -----------------------------------------
    # TOOL 5: ADVANCE ORDER STATUS
    # -----------------------------------------

    @mcp.tool()
    def advance_order_status(order_id: str, ctx: Context) -> str:
        """Advance an order to its next lifecycle status."""

        try:
            parsed_order_id = UUID(order_id)
            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:
                user = get_authenticated_user(db, authorization)

                order = advance_existing_order(
                    db=db,
                    user=user,
                    order_id=parsed_order_id
                )

                return json.dumps({
                    "success": True,
                    "order_id": str(order.id),
                    "status": order.status,
                    "message": "Order status advanced successfully."
                })

        except HTTPException as exc:
            return json.dumps({"success": False, "error": exc.detail})

        except ValueError:
            return json.dumps({
                "success": False,
                "error": "Invalid order ID format."
            })



    @mcp.tool()
    def record_order_approval(
        confirmation_id: str,
        stage: str,
        approved_amount: float | None = None,
        ctx: Context = None
    ) -> str:
        """Record an approval from the trusted application."""

        expected_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
        headers = ctx.headers or {} if ctx else {}
        provided_secret = headers.get("x-twiggy-app-secret")

        if (
            not expected_secret
            or not provided_secret
            or not hmac.compare_digest(
                expected_secret,
                provided_secret
            )
        ):
            return json.dumps({
                "success": False,
                "error": "Trusted application authorization required."
            })

        try:
            authorization = headers.get("authorization")

            with Session(engine) as db:
                user = get_authenticated_user(db, authorization)

                if stage == "first":
                    result = record_user_approval(
                        db=db,
                        user=user,
                        confirmation_id=confirmation_id
                    )

                elif stage == "high_value":
                    if approved_amount is None:
                        return json.dumps({
                            "success": False,
                            "error": "Approved amount is required."
                        })

                    result = record_high_value_approval(
                        db=db,
                        user=user,
                        confirmation_id=confirmation_id,
                        approved_amount=Decimal(str(approved_amount))
                    )

                else:
                    return json.dumps({
                        "success": False,
                        "error": "Invalid approval stage."
                    })

                return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)
