from fastapi import APIRouter, Depends, Request, Response

from app.config import settings
from app.dependencies import AuthServiceDep, CurrentSessionDep, CurrentUserDep, require_csrf
from app.errors import ForbiddenError
from app.schemas import AuthUserOut, LoginRequest, UserOut, UserRegister
from app.security import CSRF_HEADER, SESSION_COOKIE, verify_csrf_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserOut)
def register(payload: UserRegister, service: AuthServiceDep):
    return service.register(payload)


@router.post("/login", response_model=AuthUserOut)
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
    return AuthUserOut(id=user_session.user.id, name=user_session.user.name, csrf_token=user_session.csrf_token)


@router.get("/me", response_model=AuthUserOut)
def me(user_session: CurrentSessionDep):
    return AuthUserOut(id=user_session.user.id, name=user_session.user.name, csrf_token=user_session.csrf_token)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, service: AuthServiceDep):
    token = request.cookies.get(SESSION_COOKIE)
    user_session = service.session_for_token(token) if token else None
    if user_session is not None and not verify_csrf_token(
        user_session.csrf_token, request.headers.get(CSRF_HEADER)
    ):
        raise ForbiddenError("Nieprawidłowy lub brakujący token CSRF")
    if token:
        service.logout(token)
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )


@router.post("/logout-all", status_code=204, dependencies=[Depends(require_csrf)])
def logout_all(response: Response, user: CurrentUserDep, service: AuthServiceDep):
    service.logout_all(user.id)
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
