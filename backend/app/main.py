from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers.analytics import router as analytics_router
from app.routers.auth import router as auth_router
from app.routers.jobs import router as jobs_router
from app.routers.links import router as links_router
from app.routers.redirect import router as redirect_router

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(links_router)
app.include_router(jobs_router)
app.include_router(analytics_router)
app.include_router(redirect_router)


@app.get("/healthz")
def health_check():
    return {"status": "ok"}
