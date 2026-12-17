from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Project, ProjectMember, Task, User


def seed(session: Session) -> None:
    anna = User(name="Anna Nowak", email="anna.nowak@example.com")
    jan = User(name="Jan Kowalski", email="jan.kowalski@example.com")
    ewa = User(name="Ewa Wiśniewska", email="ewa.wisniewska@example.com")

    taskboard = Project(name="TaskBoard", description="Aplikacja rozwijana na laboratoriach")
    taskboard.members = [ProjectMember(user=anna, role="owner"), ProjectMember(user=jan, role="member")]
    taskboard.tasks = [
        Task(title="Przygotować środowisko", status="done", priority="high", assignee=anna),
        Task(title="Przeczytać RFC 9110", status="in_progress", priority="medium", assignee=jan),
        Task(title="Zaprojektować API", status="open", priority="low"),
    ]

    thesis = Project(name="Praca dyplomowa")
    thesis.members = [ProjectMember(user=ewa, role="owner")]
    thesis.tasks = [Task(title="Wybrać temat", status="open", priority="high", assignee=ewa)]

    session.add_all([anna, jan, ewa, taskboard, thesis])


def main() -> None:
    with Session(engine) as session:
        if session.scalar(select(func.count()).select_from(User)) > 0:
            print("Baza zawiera już dane, seed pominięty")
            return
        seed(session)
        session.commit()
        print("Dodano 3 użytkowników, 2 projekty i 4 zadania")


if __name__ == "__main__":
    main()
