import pytest
from asgi_lifespan import LifespanManager

from main import app
from core.state import state

@pytest.fixture(scope="session")
async def test_app():
    async with LifespanManager(app):
        yield app


# LifespanManager(app) does not start a web server. It simply executes your FastAPI application's lifespan context.
# this is like running the lifespan in a process and from there access all the required objects etc...(even while startup,only lifespan is executed and those objects are used)
