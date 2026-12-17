from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ForbiddenError, UnauthorizedError
from app.models import User, UserSession
from app.security import CSRF_HEADER, SESSION_COOKIE, verify_csrf_token
from app.services import AuthService, ProjectService, TaskService

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

SessionDep = Annotated[Session, Depends(get_session)]


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def verify_request_origin(request: Request) -> None:
    if request.method not in UNSAFE_METHODS:
        return
    expected = f"{request.url.scheme}://{request.url.netloc}"
    sec_fetch_site = request.headers.get("sec-fetch-site")
    if sec_fetch_site is not None and sec_fetch_site not in {"same-origin", "none"}:
        raise ForbiddenError("Żądanie z niedozwolonego źródła (CSRF)")
    origin = request.headers.get("origin")
    if origin is not None:
        if origin != expected:
            raise ForbiddenError("Nieprawidłowy nagłówek Origin")
        return
    referer = request.headers.get("referer")
    if referer is not None:
        parts = urlsplit(referer)
        if f"{parts.scheme}://{parts.netloc}" != expected:
            raise ForbiddenError("Nieprawidłowy nagłówek Referer")


def get_current_session(request: Request, service: AuthServiceDep) -> UserSession:
    token = request.cookies.get(SESSION_COOKIE)
    user_session = service.session_for_token(token) if token else None
    if user_session is None:
        raise UnauthorizedError("Wymagane zalogowanie")
    return user_session


CurrentSessionDep = Annotated[UserSession, Depends(get_current_session)]


def get_current_user(user_session: CurrentSessionDep) -> User:
    return user_session.user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def require_csrf(request: Request, user_session: CurrentSessionDep) -> None:
    if request.method not in UNSAFE_METHODS:
        return
    if not verify_csrf_token(user_session.csrf_token, request.headers.get(CSRF_HEADER)):
        raise ForbiddenError("Nieprawidłowy lub brakujący token CSRF")


def get_project_service(session: SessionDep, user: CurrentUserDep) -> ProjectService:
    return ProjectService(session, user)


def get_task_service(session: SessionDep, user: CurrentUserDep) -> TaskService:
    return TaskService(session, user)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
