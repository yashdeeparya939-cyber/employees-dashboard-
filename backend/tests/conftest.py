import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_db
from app.main import app


@pytest.fixture()
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    old = settings.database_url
    settings.database_url = f"sqlite:///{path}"
    init_db()
    with TestClient(app) as c:
        yield c
    settings.database_url = old
    try:
        Path(path).unlink(missing_ok=True)
    except PermissionError:
        pass
