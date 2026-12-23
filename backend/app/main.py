from fastapi import FastAPI
from app.routers.restaurant import router as restaurant_router
from app.routers.dish import router as dish_router
from app.routers.eval import router as eval_router
from app.routers.auth import router as auth_router
from app.routers.cart import router as cart_router
from app.routers.order import router as order_router

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food commerce backend",
    version="1.0.0"
)


@app.get("/")
def home():
    return {"message": "Welcome to Twiggy Genie API"}


app.include_router(restaurant_router)
app.include_router(dish_router)
app.include_router(eval_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)