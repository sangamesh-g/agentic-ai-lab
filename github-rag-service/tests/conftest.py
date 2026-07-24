import pytest_asyncio
from asgi_lifespan import LifespanManager

from main import app
from core.state import state

@pytest_asyncio.fixture(scope="function")
async def test_app():
    async with LifespanManager(app):
        yield app

# The scope of a pytest fixture determines how long that fixture instance lives and how many tests reuse it.

# LifespanManager(app) does not start a web server. It simply executes your FastAPI application's lifespan context.
# this is like running the lifespan in a process and from there access all the required objects etc...(even while startup,only lifespan is executed and those objects are used)
