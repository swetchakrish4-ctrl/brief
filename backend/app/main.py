"""BriefReady FastAPI application entry point."""

from __future__ import annotations

import logging
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.config import Settings, get_settings
from app.services.ai_provider import AIProviderError, build_provider
from app.services.analysis_service import InputValidationError

logger = logging.getLogger("briefready")


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": {"code": code, "message": message}})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "BriefReady turns vague client requests into structured, evidence-backed "
            "project briefs, deliverable checklists and prioritised clarification questions."
        ),
    )
    app.state.settings = settings
    app.state.ai_provider = build_provider(settings)

    allow_credentials = "*" not in settings.cors_origin_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(InputValidationError)
    async def handle_input_validation(_: Request, exc: InputValidationError) -> JSONResponse:
        return _error_response(422, "invalid_input", str(exc))

    @app.exception_handler(AIProviderError)
    async def handle_ai_provider(_: Request, exc: AIProviderError) -> JSONResponse:
        # Log only the internal detail, never request text or credentials.
        logger.warning("AI provider error [%s]: %s", exc.code, exc.detail or "no detail")
        return _error_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        message = "Invalid request. Please check the submitted fields."
        if errors:
            first = errors[0]
            location = ".".join(
                str(part) for part in first.get("loc", []) if part not in ("body", "query", "path")
            )
            if location:
                message = f"Invalid request: '{location}' is missing or has an invalid value."
        return _error_response(422, "validation_error", message)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail and "message" in detail:
            content = {"detail": detail}
        else:
            content = {
                "detail": {"code": f"http_{exc.status_code}", "message": str(detail)}
            }
        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return _error_response(
            500,
            "internal_error",
            "Something went wrong on the server. Please try again.",
        )

    # Serve the built frontend static files. The React SPA uses absolute
    # paths for its assets (/assets/*.js, /assets/*.css), so we mount the
    # assets folder at /assets. All other non-API paths (including "/" and
    # client-side routes like "/workspace") are caught by the fallback route
    # below, which serves index.html so the React SPA can handle them.
    #
    # frontend/dist lives at the project root, alongside the backend/ folder.
    # From backend/app/main.py that is two levels up, then frontend/dist. This
    # works both locally and in the Docker image as long as the Docker image
    # keeps the same layout (backend/ and frontend/ side by side).
    frontend_dist = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
    )
    frontend_assets = os.path.join(frontend_dist, "assets")

    app.include_router(api_router)

    # Serve compiled JS/CSS assets at /assets/*. The mount is checked before
    # the catch-all route below, so real asset files are served directly.
    if os.path.isdir(frontend_assets):
        app.mount(
            "/assets",
            StaticFiles(directory=frontend_assets),
            name="frontend_assets",
        )

    # SPA fallback: serve index.html for any path that is not an API route
    # and not a static asset. The empty path ("/") is also handled here.
    #
    # IMPORTANT: this route is checked AFTER the API router's routes. If a
    # request path starts with "api/" but does not match any API route, the
    # API router would normally return 404 — but this catch-all would match
    # first and serve index.html (200). To preserve correct 404 behaviour for
    # unknown /api/* paths, we explicitly reject paths that start with
    # "api/" or equal "api" here.
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/") or full_path == "api":
            raise StarletteHTTPException(status_code=404, detail="Not Found")
        return FileResponse(os.path.join(frontend_dist, "index.html"))

    return app


app = create_app()
