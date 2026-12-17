from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import UnauthorizedError
from app.models import User
from app.security import SESSION_COOKIE
from app.services import AuthService, ProjectService, TaskService

SessionDep = Annotated[Session, Depends(get_session)]


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_current_user(request: Request, service: AuthServiceDep) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    user = service.user_for_token(token) if token else None
    if user is None:
        raise UnauthorizedError("Wymagane zalogowanie")
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_project_service(session: SessionDep, user: CurrentUserDep) -> ProjectService:
    return ProjectService(session, user)


def get_task_service(session: SessionDep, user: CurrentUserDep) -> TaskService:
    return TaskService(session, user)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
