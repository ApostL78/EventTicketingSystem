from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPBearer

from app.api.v1.api import api_router
from app.core.config import settings


# Define security scheme for OpenAPI
security_scheme = HTTPBearer(auto_error=False)

tags_metadata = [
    {
        "name": "Tickets",
        "description": "Operations with tickets and reservations.",
    },
    {
        "name": "Events",
        "description": "Event management endpoints.",
    },
    {
        "name": "Admin",
        "description": "Administrative actions.",
    },
]

app = FastAPI(
    title=f"{settings.PROJECT_NAME} API",
    version=settings.VERSION,
    description=settings.PROJECT_DESCRIPTION,
    openapi_tags=tags_metadata,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
)


# Custom OpenAPI schema to include security schemes
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/health")
async def health_check():
    return {"status": "ok", "version": settings.VERSION}
