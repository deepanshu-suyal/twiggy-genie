
import json
import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session
from mcp.server.mcpserver import Context

from app.database.session import engine
from mcp_server.auth import get_authenticated_user

logger = logging.getLogger(__name__)


def register_profile_tools(mcp):

    @mcp.tool()
    def update_delivery_address(
        address: str,
        ctx: Context
    ) -> str:
        """
        Update the authenticated user's delivery address.
        The user is identified through their Bearer token.
        """

        address = address.strip()

        if not address:
            return json.dumps({
                "success": False,
                "error": "Delivery address cannot be empty."
            })

        if len(address) > 500:
            return json.dumps({
                "success": False,
                "error": "Delivery address cannot exceed 500 characters."
            })

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                if not user.profile:
                    return json.dumps({
                        "success": False,
                        "error": "User profile not found."
                    })

                user.profile.address = address

                db.commit()
                db.refresh(user.profile)

                return json.dumps({
                    "success": True,
                    "message": "Delivery address updated successfully.",
                    "address": user.profile.address
                }, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Failed to update delivery address")

            return json.dumps({
                "success": False,
                "error": "Unable to update delivery address."
            })

