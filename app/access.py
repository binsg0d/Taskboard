from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.errors import ForbiddenError
from app.models import ProjectMember, User

OWNER = "owner"
MEMBER = "member"


def role_in_project(session: Session, user: User, project_id: int) -> str | None:
    membership = session.get(ProjectMember, (project_id, user.id))
    return membership.role if membership is not None else None


def require_member(session: Session, user: User, project_id: int) -> None:
    if role_in_project(session, user, project_id) is None:
        raise ForbiddenError("Nie masz dostępu do tego projektu")


def require_owner(session: Session, user: User, project_id: int) -> None:
    if role_in_project(session, user, project_id) != OWNER:
        raise ForbiddenError("Tę operację może wykonać tylko właściciel projektu")


def member_project_ids(user: User) -> Select:
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
