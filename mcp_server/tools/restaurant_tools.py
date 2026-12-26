
import json
import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session
from mcp.server.mcpserver import Context

from app.database.session import engine
from app.services.restaurant_service import (
    search_restaurants as search_restaurants_service,
    get_restaurant_menu
)
from mcp_server.auth import get_authenticated_user

logger = logging.getLogger(__name__)


def register_restaurant_tools(mcp):

    @mcp.tool()
    def search_restaurants(
    ctx: Context,
    cuisine: str | None = None
) -> str:
        """
        Search restaurants in the authenticated user's saved city.
        The city is obtained from the user's profile, not from model input.
        Optionally filter by cuisine.
        """

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                if not user.profile or not user.profile.city:
                    return json.dumps({
                        "success": False,
                        "error": "Your profile does not have a delivery city."
                    })

                city = user.profile.city

                restaurants = search_restaurants_service(
                    db=db,
                    city=city,
                    cuisine=cuisine
                )

                results = [
                    {
                        "id": restaurant.id,
                        "name": restaurant.name,
                        "city": restaurant.city,
                        "cuisine": restaurant.cuisine,
                        "rating": (
                            float(restaurant.rating)
                            if restaurant.rating is not None
                            else None
                        ),
                        "is_open": restaurant.is_open,
                        "price_band": restaurant.price_band
                    }
                    for restaurant in restaurants
                ]

                return json.dumps({
                    "success": True,
                    "city": city,
                    "restaurants": results
                }, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Restaurant search failed")
            return json.dumps({
                "success": False,
                "error": "Unable to search restaurants."
            }, ensure_ascii=False)



    @mcp.tool()
    def get_my_profile(ctx: Context) -> str:
        """
        Retrieve the authenticated user's food preferences.
        """

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:

                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                profile = user.profile

                if not profile:
                    return json.dumps({
                        "success": False,
                        "error": "User profile not found."
                    })

                result = {
                    "success": True,
                    "city": profile.city,
                    "diet": profile.diet,
                    "address": profile.address,
                    "allergens": profile.allergens or [],
                    "default_budget": (
                        float(profile.default_budget)
                        if profile.default_budget is not None
                        else None
                    )
                }

                return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Profile retrieval failed")
            return json.dumps({
                "success": False,
                "error": "Unable to retrieve user profile."
            }, ensure_ascii=False)



    @mcp.tool()
    def get_menu(ctx: Context, restaurant_id: str) -> str:
        """
        Get a restaurant's complete menu.
        Requires authentication.
        """

        authorization = (ctx.headers or {}).get("authorization")

        try:
            with Session(engine) as db:

                # Verify authenticated user
                user = get_authenticated_user(
                    db=db,
                    authorization=authorization
                )

                if not user:
                    return json.dumps({
                        "success": False,
                        "error": "Authentication required."
                    })

                restaurant, dishes = get_restaurant_menu(
                    db=db,
                    restaurant_id=restaurant_id
                )

                if not restaurant:
                    return json.dumps({
                        "success": False,
                        "error": "Restaurant not found."
                    })

                result = {
                    "success": True,
                    "restaurant": {
                        "id": restaurant.id,
                        "name": restaurant.name,
                        "city": restaurant.city,
                        "cuisine": restaurant.cuisine,
                        "rating": (
                            float(restaurant.rating)
                            if restaurant.rating is not None
                            else None
                        ),
                        "is_open": restaurant.is_open,
                        "price_band": restaurant.price_band
                    },
                    "dishes": [
                        {
                            "id": dish.id,
                            "restaurant_id": dish.restaurant_id,
                            "name": dish.name,
                            "veg_type": dish.veg_type,
                            "jain_friendly": dish.jain_friendly,
                            "spice_level": dish.spice_level,
                            "allergens": dish.allergens or [],
                            "price": float(dish.price),
                            "prep_minutes": dish.prep_minutes,
                            "rating": (
                                float(dish.rating)
                                if dish.rating is not None
                                else None
                            )
                        }
                        for dish in dishes
                    ]
                }

                return json.dumps(result, ensure_ascii=False)

        except HTTPException as exc:
            return json.dumps({
                "success": False,
                "error": str(exc.detail)
            }, ensure_ascii=False)

        except Exception:
            logger.exception("Menu retrieval failed")
            return json.dumps({
                "success": False,
                "error": "Unable to retrieve restaurant menu."
            }, ensure_ascii=False)