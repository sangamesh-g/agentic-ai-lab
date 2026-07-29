import pytest
import pytest_asyncio

from asgi_lifespan import LifespanManager
from httpx import AsyncClient, ASGITransport

from main import app

ACCESS_TOKEN = (
    "YOUR_TOKEN_HERE"
)


# ---------------------------------------------------------
# Application lifespan
# Starts ONCE for the entire pytest session
# ---------------------------------------------------------
@pytest_asyncio.fixture(scope="session", autouse=True)
async def app_lifespan():
    async with LifespanManager(app):
        yield


# The scope of a pytest fixture determines how long that fixture instance lives and how many tests reuse it.

# LifespanManager(app) does not start a web server. It simply executes your FastAPI application's lifespan context.
# this is like running the lifespan in a process and from there access all the required objects etc...(even while startup,only lifespan is executed and those objects are used)

# ---------------------------------------------------------
# Shared HTTP client
# Does NOT start/stop lifespan
# ---------------------------------------------------------
@pytest_asyncio.fixture(scope="session")
async def client():

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        yield client


# ---------------------------------------------------------
# Auth headers
# ---------------------------------------------------------
@pytest.fixture(scope="session")
def auth_headers():

    return {
        "Authorization": f"Bearer {ACCESS_TOKEN}"
    }


# ---------------------------------------------------------
# Shared Question
# ---------------------------------------------------------
def question_project_roles() -> str:

    return (
        "Tell me all the roles in the project, "
        "how universities and ambassadors are created or registered, "
        "who manages all of these things, "
        "who can create a university, "
        "and how many people can belong to a university "
        "(for example, ambassadors, leads, etc.)."
    )