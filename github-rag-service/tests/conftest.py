import pytest
import pytest_asyncio

from asgi_lifespan import LifespanManager
from httpx import AsyncClient, ASGITransport

from main import app

ACCESS_TOKEN = (
    "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzEyMyIsInVzZXJuYW1lIjoic2FuZ3UiLCJlbWFpbCI6InNhbmd1QGV4YW1wbGUuY29tIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzg4Njg3MDA0fQ.eCOnExIMjjJLYcr0hdXym_f5jz1hSR4YqeUwtTNedfaDP8vY8PjsVUoWjIkoopx0uYt5rlNmCKaOYz3CNh59Q3iIRJFXtij3Jn4qoDHlNm7QdeizL07r1u2xymPTafTuFRQ6xWo1I0FNKEz58ikI5MPrXKWe-UIRDRMwszrHzabPAOYtONalZZ0aQqGYFcoL0E2G8z24ZFJPh1SDwa_rAsEf9OvbtOvFWHwyNjjTlxR1trsyTCPRGOosdIOqRJ5tei1aB40RfJ1ruHdlsifa2L7UPJjTwzae4r20pUE8mDpNaC_jx-z-85fkuC60LANF46yr0dzr-0-zCXZXz80GK_sgcOwKzdA5ym3sPBdvWOlL2Zfzt4wedu7yAAndWpAJWAr6R5OZh9ifJKbWk_15wOl7Wv19dGCxfDgW2oLzUmJ18xElqpO71_K8EjQqAyuY9esM66m3GIBI1YPnRn3yNyeMq0x3KMVsvOjiYnpFuAL51cfdx8GdPHzfc4q5loG87RT-pbHj-He1FYDEhHN-yXonYsgVBXAApb7Ci0rmxkKCPJ4L1f4tsWWMd9APIvilHu9smWcTkRn5RfnFpKahg3nh36JxmgjYE8oz8JjLfR98Jy1U0hDjVoX5kR9ACjlcXxCIdP9wA9L8yyj67sDXVwE3eGaUugLU0cTk2MNpyYw"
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