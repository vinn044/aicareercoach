"""Serve React, FastAPI, and Django on the same origin."""
from pathlib import Path

from starlette.responses import FileResponse
from starlette.routing import Mount, Route, Router
from starlette.staticfiles import StaticFiles

from backend.asgi import application as django_app
from backend.main import app as career_api

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


async def homepage(request):
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})


async def favicon(request):
    return FileResponse(DIST / "favicon.svg")


async def application_api(scope, receive, send):
    path = scope["path"]
    if path in {"/docs", "/redoc", "/openapi.json"} or (
        path.startswith("/api/") and not path.startswith("/api/auth/")
    ):
        await career_api(scope, receive, send)
    else:
        await django_app(scope, receive, send)


routes = []
if (DIST / "index.html").is_file():
    routes = [
        Route("/", homepage),
        Route("/favicon.svg", favicon),
        Mount("/assets", StaticFiles(directory=DIST / "assets")),
    ]

application = Router(routes, default=application_api)
