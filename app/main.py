from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.dependencies import get_current_user, require_csrf, verify_request_origin
from app.errors import ForbiddenError, problem, register_error_handlers
from app.routers import auth, projects, tasks, users
from app.schemas import Problem

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title=settings.app_title,
    responses={
        400: {"model": Problem},
        401: {"model": Problem},
        403: {"model": Problem},
        404: {"model": Problem},
        409: {"model": Problem},
        422: {"model": Problem},
        429: {"model": Problem},
    },
)

register_error_handlers(app)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    try:
        verify_request_origin(request)
    except ForbiddenError as exc:
        response = problem(403, str(exc))
    else:
        response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-eval'"
    return response


login_required = [Depends(get_current_user), Depends(require_csrf)]

app.include_router(auth.router)
app.include_router(users.router, dependencies=login_required)
app.include_router(projects.router, dependencies=login_required)
app.include_router(tasks.router, dependencies=login_required)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
