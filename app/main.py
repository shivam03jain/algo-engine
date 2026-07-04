from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.config import settings

app = FastAPI(
    title="Algo Engine",
    description="An algo Trading Engine for automated trading",
    version="0.1.0",
)

# Mount all auth routes under the main app
app.include_router(auth_router)

@app.get("/")
async def root():
    """
    Root endpoint for the API
    """
    return {
        "status": "running",
        "app_name": settings.app_name,
        "app_version": settings.app_version
    }


@app.get("/health")
async def health():
    """
    Health check endpoint for the API
    """
    return {
        "status": "healthy",
        "message": "Algo Trading Engine is healthy!"
    }