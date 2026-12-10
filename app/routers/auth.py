from fastapi import APIRouter

from app.dependencies import AuthServiceDep
from app.schemas import UserOut, UserRegister

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserOut)
def register(payload: UserRegister, service: AuthServiceDep):
    return service.register(payload)
