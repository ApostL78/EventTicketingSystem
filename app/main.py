from fastapi import FastAPI

from app.core.config import settings


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
)


@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "0.1.0"}


# Import and include routers here later
# from app.api.v1.api import api_router
# app.include_router(api_router, prefix=settings.API_V1_STR)
