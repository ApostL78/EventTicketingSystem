from pathlib import Path


def test_project_structure():
    """Verify critical directories and files exist."""
    root = Path(".")

    directories = [
        "app",
        "app/core",
        "app/api",
        "app/api/v1/endpoints",
        "app/services",
        "app/repositories",
        "app/models",
        "app/schemas",
        "app/workers",
        "migrations",
        "tests",
    ]

    files = [
        "pyproject.toml",
        ".env",
        ".env.example",
    ]

    for directory in directories:
        assert (root / directory).is_dir(), f"Directory missing: {directory}"

    for file in files:
        assert (root / file).is_file(), f"File missing: {file}"


def test_imports():
    """Verify key dependencies are installed and importable."""
    import aio_pika  # noqa: F401
    import alembic  # noqa: F401
    import asyncpg  # noqa: F401
    import fastapi  # noqa: F401
    import jose  # noqa: F401
    import passlib  # noqa: F401
    import sqlalchemy  # noqa: F401
    import uvicorn  # noqa: F401

    assert fastapi.__version__
    assert sqlalchemy.__version__
    assert alembic.__version__
    assert uvicorn.__version__
    assert aio_pika.__version__
