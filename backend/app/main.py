import os

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.restaurant import router as restaurant_router
from app.routers.dish import router as dish_router
from app.routers.eval import router as eval_router
from app.routers.auth import router as auth_router
from app.routers.cart import router as cart_router
from app.routers.order import router as order_router
from app.routers.chat import router as chat_router


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food commerce backend",
    version="1.0.0"
)


# CORS configuration
frontend_origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

if frontend_origin:
    allowed_origins.append(frontend_origin)


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health / Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


# API routers
app.include_router(restaurant_router)
app.include_router(dish_router)
app.include_router(eval_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(chat_router)
