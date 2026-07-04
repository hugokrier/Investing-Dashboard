from fastapi import APIRouter

from backend.brokers.registry import list_brokers
from backend.dependencies import CurrentUser
from backend.schemas import UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(user: CurrentUser) -> UserOut:
    return user


@router.get("/brokers")
def get_supported_brokers() -> dict:
    return {"brokers": list_brokers()}
