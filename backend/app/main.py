
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.restaurant import router as restaurant_router
from app.routers.dish import router as dish_router
from app.routers.eval import router as eval_router
from app.routers.auth import router as auth_router
from app.routers.cart import router as cart_router
from app.routers.order import router as order_router
from app.routers.chat import router as chat_router
from app.routers.auth import router as auth_router


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food commerce backend",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API"
    }


app.include_router(restaurant_router)
app.include_router(dish_router)
app.include_router(eval_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(chat_router)
app.include_router(auth_router)
