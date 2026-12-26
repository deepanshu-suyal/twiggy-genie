
import json
import os
import hmac
import logging

from uuid import UUID
from decimal import Decimal
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session
from mcp.server.mcpserver import Context
from dotenv import load_dotenv

from app.database.session import engine

from app.services.order_service import (
    preview_order as create_order_preview,
    place_order as create_order,
    track_order as get_order_status,
    cancel_order as cancel_existing_order,
    advance_order_status as advance_existing_order,
    record_user_approval,
    record_high_value_approval,
    get_confirmation_for_approval,
)

from mcp_server.auth import get_authenticated_user


load_dotenv()

logger = logging.getLogger(__name__)


def register_order_tools(mcp):

    # =========================================
    # TOOL 1: PREVIEW ORDER
    # =========================================

    @mcp.tool()
    def preview_order(ctx: Context) -> str:
        """Preview the authenticated user's cart before ordering."""

        try:
            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                preview = create_order_preview(
                    db=db,
                    user=user
                )

                result = {
                    "success": True,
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
                        preview["total_amount"] > Decimal("2000.00")
                }

                return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Order preview failed")

            return json.dumps({
                "success": False,
                "error": "Unable to preview your order."
            }, ensure_ascii=False)


    # =========================================
    # TOOL 2: PLACE ORDER
    # =========================================

    
    @mcp.tool()
    def place_order(
        confirmation_id: str,
        ctx: Context = None
    ) -> str:
        """
        Place an order using its preview confirmation ID.

        Approval must already have been recorded through the
        trusted record_order_approval application flow.
        """

        try:
            if ctx is None:
                return json.dumps({
                    "success": False,
                    "error": "Authentication context is missing."
                })

            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:

                # 1. Authenticate user
                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                # 2. Validate confirmation ownership, expiry and reuse
                confirmation = get_confirmation_for_approval(
                    db=db,
                    user=user,
                    confirmation_id=confirmation_id
                )

                # 3. Verify first approval was already recorded
                if not confirmation.user_approved:
                    return json.dumps({
                        "success": False,
                        "error": "Explicit user approval is required before placing this order."
                    }, ensure_ascii=False)

                # 4. Verify second approval for high-value orders
                if confirmation.total_amount > Decimal("2000.00"):

                    if not confirmation.high_value_approved:
                        return json.dumps({
                            "success": False,
                            "additional_confirmation_required": True,
                            "required_amount": float(
                                confirmation.total_amount
                            ),
                            "error": "Additional approval for the exact order amount is required."
                        }, ensure_ascii=False)

                # 5. Place order through existing service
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

        except Exception:
            logger.exception("Order placement failed")

            return json.dumps({
                "success": False,
                "error": "Unable to place order."
            }, ensure_ascii=False)


    # =========================================
    # TOOL 3: TRACK ORDER
    # =========================================

    @mcp.tool()
    def track_order(order_id: str, ctx: Context) -> str:
        """Track an order belonging to the authenticated user."""

        try:
            parsed_order_id = UUID(order_id)

            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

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
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)

        except ValueError:
            return json.dumps({
                "success": False,
                "error": "Invalid order ID format."
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Order tracking failed")

            return json.dumps({
                "success": False,
                "error": "Unable to track order."
            }, ensure_ascii=False)


    # =========================================
    # TOOL 4: CANCEL ORDER
    # =========================================

    @mcp.tool()
    def cancel_order(order_id: str, ctx: Context) -> str:
        """Cancel an eligible order belonging to the user."""

        try:
            parsed_order_id = UUID(order_id)

            authorization = (ctx.headers or {}).get("authorization")

            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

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
                }, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)

        except ValueError:
            return json.dumps({
                "success": False,
                "error": "Invalid order ID format."
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Order cancellation failed")

            return json.dumps({
                "success": False,
                "error": "Unable to cancel order."
            }, ensure_ascii=False)


    # =========================================
    # TOOL 5: ADVANCE ORDER STATUS
    # =========================================

    # @mcp.tool()
    # def advance_order_status(order_id: str, ctx: Context) -> str:
    #     """Advance an order to its next lifecycle status."""

    #     try:
    #         parsed_order_id = UUID(order_id)

    #         authorization = (ctx.headers or {}).get("authorization")

    #         with Session(engine) as db:

    #             user = get_authenticated_user(
    #                 db=db,
    #                 authorization=authorization
    #             )

    #             order = advance_existing_order(
    #                 db=db,
    #                 user=user,
    #                 order_id=parsed_order_id
    #             )

    #             return json.dumps({
    #                 "success": True,
    #                 "order_id": str(order.id),
    #                 "status": order.status,
    #                 "message": "Order status advanced successfully."
    #             }, ensure_ascii=False)

    #     except HTTPException as exc:
    #         return json.dumps({
    #             "success": False,
    #             "error": exc.detail
    #         }, ensure_ascii=False)

    #     except ValueError:
    #         return json.dumps({
    #             "success": False,
    #             "error": "Invalid order ID format."
    #         }, ensure_ascii=False)

    #     except Exception:
    #         logger.exception("Order status advancement failed")

    #         return json.dumps({
    #             "success": False,
    #             "error": "Unable to advance order status."
    #         }, ensure_ascii=False)


    # =========================================
    # TOOL 6: RECORD ORDER APPROVAL
    # INTERNAL TRUSTED APPLICATION TOOL
    # =========================================

    @mcp.tool()
    def record_order_approval(
        confirmation_id: str,
        stage: str,
        approved_amount: float | None = None,
        ctx: Context = None
    ) -> str:
        """
        Record approval through the trusted Genie application.
        """

        headers = ctx.headers or {} if ctx else {}

        expected_secret = os.getenv("TWIGGY_MCP_APP_SECRET")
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

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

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

                return json.dumps(
                    result,
                    ensure_ascii=False
                )

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": exc.detail
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Recording order approval failed")

            return json.dumps({
                "success": False,
                "error": "Unable to record order approval."
            }, ensure_ascii=False)
