from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .routers import ai, auth, org, workforce


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Workforce Management API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/example")
def example() -> dict[str, str]:
    return {"message": "Workforce Management API is running"}


app.include_router(auth.router)
app.include_router(org.router)
app.include_router(workforce.router)
app.include_router(ai.router)


def _static_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "frontend" / "out"


def mount_frontend() -> None:
    static_dir = _static_dir()
    if not static_dir.exists():
        return
    index_file = static_dir / "index.html"
    assets_dir = static_dir / "_next"
    if assets_dir.exists():
        app.mount("/_next", StaticFiles(directory=assets_dir), name="next-assets")
    root = static_dir.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        if full_path:
            target = (static_dir / full_path).resolve()
            if target.is_relative_to(root):
                if target.is_file():
                    return FileResponse(target)
                if target.is_dir():
                    nested = target / "index.html"
                    if nested.is_file():
                        return FileResponse(nested)
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built")


mount_frontend()

