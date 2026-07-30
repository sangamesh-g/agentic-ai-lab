import pytest
import pytest_asyncio

from asgi_lifespan import LifespanManager
from httpx import AsyncClient, ASGITransport

from main import app

ACCESS_TOKEN = (
    "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzEyMyIsInVzZXJuYW1lIjoic2FuZ3UiLCJlbWFpbCI6InNhbmd1QGV4YW1wbGUuY29tIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzg1NzMzMzQ4fQ.CC3wBFpPs-1mZzEZA3V6HLRt6OajaSI7CavqtxiOsQ1QBunoWA_PHzHWkya118ablns9yrCQV5KrQydbcJwfDRU0WFPJCjLNv70hD6bBe1AAVLoB4wQSXTJkmB2OCjkCPNXLNK7clHU_-5xarFleAuBF2u2X01Sr5sfhds3Uw1aQse0v2uQI8RHxLveM6yT2BVbtCtEmh9pwjDYalppGIYbaXBsFj5xDnCGQWxuARsijbQkex4Ur7Zu9bdaGEZ52815l2msQpAe6vDNsV8bTZmLaEpHUzSp9noyPa0N-94yErTQowY2ZcAlv0PhEh_tWlfZsWeC4fLIgLh9Aob7C4N7JGKlJ3YqhEc8A8XjE9WwBOZ3bpbkKW5l4g2CHV-UfyFVuKjbIiLH-PjkXdBMxUJ7aZeaHFABva3IME0E0jqqP6hLszgYigdBaJ0WSoVKEb67pHlA5oWUKaGuUAwMNiDFrw0SZ6rjKYcAyVvJxXfY_YZspe12QFUfcm3Wnekh8FOVY4t0F6OMsrPba8N2d4KJsH2tIA9tQJVnz6J0G_h_WhhS8AdtPaIptzxRz-9XiOUQa5fja-dCkeJljWy71KVsrQRFPZz05kHPvEkv45k2KA8j09S4hRVHoltvV4LE7zqwAInj03HnsOwSPUm-lJUHLABbscROQM7p6JzpoDLs"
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