from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


client = TestClient(app)


def test_docs_endpoint():
    """Test /docs endpoint returns 200"""
    response = client.get("/docs")
    assert response.status_code == 200


def test_openapi_endpoint():
    """Test /openapi.json endpoint returns 200 and valid structure"""
    url = f"{settings.API_V1_STR}/openapi.json"
    response = client.get(url)
    assert response.status_code == 200
    schema = response.json()

    assert "openapi" in schema
    assert "info" in schema
    assert "paths" in schema
    assert "components" in schema


def test_openapi_metadata():
    """Test OpenAPI info metadata"""
    url = f"{settings.API_V1_STR}/openapi.json"
    response = client.get(url)
    schema = response.json()
    info = schema["info"]

    # These should fail initially until configured
    assert info["title"] == "EventTicketingSystem API"
    assert info["version"] == "1.0.0"
    assert "description" in info
    assert "Core inventory and reservation engine" in info["description"]


def test_openapi_tags():
    """Test OpenAPI tags definition"""
    url = f"{settings.API_V1_STR}/openapi.json"
    response = client.get(url)
    schema = response.json()

    # Check if tags are defined in the root object (if we set openapi_tags
    # in FastAPI init).
    # The 'tags' field in root is optional but good for grouping descriptions.
    # We can also check if paths have tags.

    # But strict requirement is: "Define tags_metadata for grouping" in main.py
    # which populates the top-level 'tags' list in openapi.json.

    assert "tags" in schema
    tags = {t["name"]: t for t in schema["tags"]}
    assert "Tickets" in tags
    assert "Events" in tags
    assert "Admin" in tags


def test_openapi_security_schemes():
    """Test OpenAPI security schemes definition"""
    url = f"{settings.API_V1_STR}/openapi.json"
    response = client.get(url)
    schema = response.json()

    components = schema.get("components", {})
    security_schemes = components.get("securitySchemes", {})

    assert "BearerAuth" in security_schemes
    assert security_schemes["BearerAuth"]["type"] == "http"
    assert security_schemes["BearerAuth"]["scheme"] == "bearer"
