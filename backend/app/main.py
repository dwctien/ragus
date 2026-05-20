import sys
from pathlib import Path, PurePosixPath

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.router import api_router
from app.core.config import settings


print("[STARTUP] creating FastAPI app")


class PDFOnlyStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        requested_path = PurePosixPath(path)

        if requested_path.name != path or requested_path.suffix.lower() != ".pdf":
            raise HTTPException(status_code=404)

        return await super().get_response(path, scope)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="RAGUS backend API for university-policy QA.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files", PDFOnlyStaticFiles(directory=str(BACKEND_DIR / "data")), name="files")
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
print("[STARTUP] routers mounted")


@app.get("/", tags=["health"])
def root_health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


print("[STARTUP] app ready")
