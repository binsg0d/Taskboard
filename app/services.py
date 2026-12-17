import math
import threading
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.access import MEMBER, OWNER, member_project_ids, require_member, require_owner, role_in_project
from app.config import settings
from app.errors import ConflictError, InvalidReferenceError, NotFoundError, TooManyRequestsError, UnauthorizedError
from app.models import Project, ProjectMember, Task, User, UserSession
from app.schemas import (
    LoginRequest,
    MemberAdd,
    MemberOut,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    Status,
    TaskCreate,
    TaskUpdate,
    UserRegister,
)
from app.security import hash_password, needs_rehash, new_csrf_token, new_session_token, verify_password

LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 15 * 60
_failed_logins: dict[str, list[float]] = {}
_failed_logins_lock = threading.Lock()


class ProjectService:
    def __init__(self, session: Session, user: User) -> None:
        self.session = session
        self.user = user

    def list_projects(self) -> list[ProjectOut]:
        query = (
            select(Project, func.count(Task.id))
            .outerjoin(Project.tasks)
            .where(Project.id.in_(member_project_ids(self.user)))
            .group_by(Project.id)
            .order_by(Project.id)
        )
        return [self._to_out(project, task_count) for project, task_count in self.session.execute(query)]

    def get_project(self, project_id: int) -> ProjectOut:
        project = self._get_as_member(project_id)
        return self._to_out(project, self._count_tasks(project_id))

    def create_project(self, data: ProjectCreate) -> ProjectOut:
        self._ensure_unique_name(data.name)
        project = Project(**data.model_dump())
        project.members.append(ProjectMember(user=self.user, role=OWNER))
        self.session.add(project)
        self.session.commit()
        return self._to_out(project, 0)

    def update_project(self, project_id: int, data: ProjectUpdate) -> ProjectOut:
        project = self._get_as_owner(project_id)
        changes = data.model_dump(exclude_unset=True)
        if "name" in changes:
            self._ensure_unique_name(changes["name"], project_id)
        for field, value in changes.items():
            setattr(project, field, value)
        self.session.commit()
        return self._to_out(project, self._count_tasks(project_id))

    def delete_project(self, project_id: int) -> None:
        project = self._get_as_owner(project_id)
        if self._count_tasks(project_id) > 0:
            raise ConflictError("Projekt zawiera zadania i nie może zostać usunięty")
        self.session.delete(project)
        self.session.commit()

    def list_members(self, project_id: int) -> list[MemberOut]:
        self._get_as_member(project_id)
        query = select(ProjectMember).where(ProjectMember.project_id == project_id).order_by(ProjectMember.user_id)
        return [self._member_out(membership) for membership in self.session.scalars(query)]

    def add_member(self, project_id: int, data: MemberAdd) -> MemberOut:
        self._get_as_owner(project_id)
        user = self.session.get(User, data.user_id)
        if user is None:
            raise InvalidReferenceError("user_id", f"Użytkownik {data.user_id} nie istnieje")
        if self.session.get(ProjectMember, (project_id, user.id)) is not None:
            raise ConflictError("Użytkownik jest już członkiem projektu")
        membership = ProjectMember(project_id=project_id, user=user, role=MEMBER)
        self.session.add(membership)
        self.session.commit()
        return self._member_out(membership)

    def remove_member(self, project_id: int, user_id: int) -> None:
        self._get_as_owner(project_id)
        membership = self.session.get(ProjectMember, (project_id, user_id))
        if membership is None:
            raise NotFoundError(f"Użytkownik {user_id} nie jest członkiem projektu")
        if membership.role == OWNER:
            raise ConflictError("Nie można usunąć właściciela projektu")
        self.session.delete(membership)
        self.session.commit()

    def _get_or_raise(self, project_id: int) -> Project:
        project = self.session.get(Project, project_id)
        if project is None:
            raise NotFoundError(f"Projekt {project_id} nie istnieje")
        return project

    def _get_as_member(self, project_id: int) -> Project:
        project = self._get_or_raise(project_id)
        require_member(self.session, self.user, project_id)
        return project

    def _get_as_owner(self, project_id: int) -> Project:
        project = self._get_or_raise(project_id)
        require_owner(self.session, self.user, project_id)
        return project

    def _ensure_unique_name(self, name: str, project_id: int | None = None) -> None:
        other = self.session.scalar(select(Project).where(Project.name == name))
        if other is not None and other.id != project_id:
            raise ConflictError("Projekt o tej nazwie już istnieje")

    def _count_tasks(self, project_id: int) -> int:
        return self.session.scalar(select(func.count()).select_from(Task).where(Task.project_id == project_id))

    def _to_out(self, project: Project, task_count: int) -> ProjectOut:
        return ProjectOut(id=project.id, name=project.name, description=project.description, task_count=task_count)

    def _member_out(self, membership: ProjectMember) -> MemberOut:
        return MemberOut(user_id=membership.user_id, name=membership.user.name, role=membership.role)


class TaskService:
    def __init__(self, session: Session, user: User) -> None:
        self.session = session
        self.user = user

    def list_tasks(
        self,
        status: Status | None = None,
        project_id: int | None = None,
        assignee_id: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Task], int]:
        query = select(Task).where(Task.project_id.in_(member_project_ids(self.user)))
        if status is not None:
            query = query.where(Task.status == status)
        if project_id is not None:
            query = query.where(Task.project_id == project_id)
        if assignee_id is not None:
            query = query.where(Task.assignee_id == assignee_id)
        total = self.session.scalar(select(func.count()).select_from(query.subquery()))
        items = self.session.scalars(query.order_by(Task.id).limit(limit).offset(offset)).all()
        return list(items), total

    def get_task(self, task_id: int) -> Task:
        task = self.session.get(Task, task_id)
        if task is None:
            raise NotFoundError(f"Zadanie {task_id} nie istnieje")
        require_member(self.session, self.user, task.project_id)
        return task

    def create_task(self, data: TaskCreate) -> Task:
        if self.session.get(Project, data.project_id) is None:
            raise InvalidReferenceError("project_id", f"Projekt {data.project_id} nie istnieje")
        require_member(self.session, self.user, data.project_id)
        self._ensure_assignee_is_member(data.project_id, data.assignee_id)
        self._ensure_unique_title(data.project_id, data.title)
        task = Task(**data.model_dump())
        self.session.add(task)
        self.session.commit()
        return task

    def update_task(self, task_id: int, data: TaskUpdate) -> Task:
        task = self.get_task(task_id)
        changes = data.model_dump(exclude_unset=True)
        if "assignee_id" in changes:
            self._ensure_assignee_is_member(task.project_id, changes["assignee_id"])
        if "title" in changes:
            self._ensure_unique_title(task.project_id, changes["title"], task_id)
        for field, value in changes.items():
            setattr(task, field, value)
        self.session.commit()
        return task

    def delete_task(self, task_id: int) -> None:
        task = self.get_task(task_id)
        self.session.delete(task)
        self.session.commit()

    def _ensure_assignee_is_member(self, project_id: int, assignee_id: int | None) -> None:
        if assignee_id is None:
            return
        assignee = self.session.get(User, assignee_id)
        if assignee is None or role_in_project(self.session, assignee, project_id) is None:
            raise InvalidReferenceError("assignee_id", f"Użytkownik {assignee_id} nie jest członkiem projektu")

    def _ensure_unique_title(self, project_id: int, title: str, task_id: int | None = None) -> None:
        other = self.session.scalar(select(Task).where(Task.project_id == project_id, Task.title == title))
        if other is not None and other.id != task_id:
            raise ConflictError("Zadanie o tym tytule już istnieje w projekcie")


class AuthService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def register(self, data: UserRegister) -> User:
        if self._find_by_email(data.email) is not None:
            raise ConflictError("Konto z tym adresem e-mail już istnieje")
        user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
        self.session.add(user)
        self.session.commit()
        return user

    def login(self, data: LoginRequest) -> UserSession:
        self._check_login_rate_limit(data.email)
        user = self._find_by_email(data.email)
        if user is None or user.password_hash is None or not verify_password(user.password_hash, data.password):
            self._record_failed_login(data.email)
            raise UnauthorizedError("Nieprawidłowy e-mail lub hasło")
        self._clear_failed_logins(data.email)
        if needs_rehash(user.password_hash):
            user.password_hash = hash_password(data.password)
        expires_at = datetime.now(UTC) + timedelta(minutes=settings.session_ttl_minutes)
        user_session = UserSession(
            token=new_session_token(),
            user=user,
            csrf_token=new_csrf_token(),
            expires_at=expires_at,
        )
        self.session.add(user_session)
        self.session.commit()
        return user_session

    def session_for_token(self, token: str) -> UserSession | None:
        user_session = self.session.get(UserSession, token)
        if user_session is None or user_session.expires_at <= datetime.now(UTC):
            return None
        return user_session

    def user_for_token(self, token: str) -> User | None:
        user_session = self.session_for_token(token)
        return user_session.user if user_session is not None else None

    def logout(self, token: str) -> None:
        user_session = self.session.get(UserSession, token)
        if user_session is not None:
            self.session.delete(user_session)
            self.session.commit()

    def logout_all(self, user_id: int) -> None:
        self.session.execute(delete(UserSession).where(UserSession.user_id == user_id))
        self.session.commit()

    def _find_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def _check_login_rate_limit(self, email: str) -> None:
        key = email.strip().lower()
        now = time.monotonic()
        with _failed_logins_lock:
            attempts = [ts for ts in _failed_logins.get(key, []) if now - ts < LOGIN_WINDOW_SECONDS]
            if attempts:
                _failed_logins[key] = attempts
            else:
                _failed_logins.pop(key, None)
            if len(attempts) >= LOGIN_MAX_ATTEMPTS:
                retry_after = max(1, math.ceil(LOGIN_WINDOW_SECONDS - (now - attempts[0])))
                raise TooManyRequestsError(
                    "Zbyt wiele nieudanych prób logowania. Spróbuj ponownie później",
                    retry_after,
                )

    def _record_failed_login(self, email: str) -> None:
        key = email.strip().lower()
        now = time.monotonic()
        with _failed_logins_lock:
            attempts = [ts for ts in _failed_logins.get(key, []) if now - ts < LOGIN_WINDOW_SECONDS]
            attempts.append(now)
            _failed_logins[key] = attempts

    def _clear_failed_logins(self, email: str) -> None:
        key = email.strip().lower()
        with _failed_logins_lock:
            _failed_logins.pop(key, None)
