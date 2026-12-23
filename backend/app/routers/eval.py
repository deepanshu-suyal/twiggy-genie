
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import engine
from app.schemas.auth import EvalTokenRequest, EvalTokenResponse
from app.services.auth_service import create_eval_user

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


def get_db():
    with Session(engine) as session:
        yield session


@router.post("/token", response_model=EvalTokenResponse)
def create_evaluation_token(
    profile: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    token = create_eval_user(db, profile)

    return {"token": token}
