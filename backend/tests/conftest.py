import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    # raise_server_exceptions=False: los errores inesperados devuelven la respuesta 500 real.
    return TestClient(app, raise_server_exceptions=False)
