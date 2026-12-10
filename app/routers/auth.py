from fastapi import APIRouter, Request, Response

from app.config import settings
from app.dependencies import AuthServiceDep, CurrentUserDep
from app.schemas import LoginRequest, UserOut, UserRegister
from app.security import SESSION_COOKIE

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserOut)
def register(payload: UserRegister, service: AuthServiceDep):
    return service.register(payload)


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, service: AuthServiceDep):
    user_session = service.login(payload)
    response.set_cookie(
        SESSION_COOKIE,
        user_session.token,
        max_age=settings.session_ttl_minutes * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
    return user_session.user


@router.get("/me", response_model=UserOut)
def me(user: CurrentUserDep):
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, service: AuthServiceDep):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        service.logout(token)
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )


@router.post("/logout-all", status_code=204)
def logout_all(response: Response, user: CurrentUserDep, service: AuthServiceDep):
    service.logout_all(user.id)
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
