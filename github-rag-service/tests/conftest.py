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


from fastapi.testclient import TestClient
import pytest

@pytest.fixture(scope="session")
def client():

    with TestClient(app) as client:
        yield client


def question_project_roles() -> str:
    return (
        "Tell me all the roles in the project, "
        "how universities and ambassadors are created or registered, "
        "who manages all of these things, "
        "who can create a university, "
        "and how many people can belong to a university "
        "(for example, ambassadors, leads, etc.)."
    )

ACCESS_TOKEN = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzEyMyIsInVzZXJuYW1lIjoic2FuZ3UiLCJlbWFpbCI6InNhbmd1QGV4YW1wbGUuY29tIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzg3NDc5NjIzfQ.gQ7d0UFJHXx9mCAsvV2TK1FCm5TTTJwb-IJFWjJTlMO5oxfkKV24hAdiY_R5B525t8lmHwUQRwJ8Uv-O1bZxqOyVE4VYbCI6WJ5RKrHPdA__uMnDKBBIC69zTFxUu3-QR-IU-uoTIGCDCrRlF1GcM1CnFgVGt10iSD3Ck6R2KXCioUTFxcMCErrgotBebR_xyICizcYwuGy9tG_Ituim-zExQwMZpvPKRkhM6m86rxnefo6XVAJQfvpoOGUsOGwegW5TqGnYCuuKr1uDaJ4cbs8mRBCcz46b7FHD8jB2arQCaWuKJRZ7tXO-fhFLGCfpgr1PTOZ2xRaLXgk_O5IXljIRL_L-IyXM7TIwLNUKykdPruN2lLD-fmsm7p__86Uzsp_v-jKRPw8ox5bGqe5czXku_2QGxUzPeLsVCNVOTekFZmHTLo9s5VU6FHW9ObE-oppdV36xfcMipV4sLZvkYzfPLH5I7DLwgh3zZEowdvtRxzKU3LezDfdE9VPxAMJdrsX4wIZFlO7SDmkHoAK9OrSjb7ULteW8NmZFuWO3vTKDjfbqnbH3YidKvGy1M6mm2rlt72Tw8c_YYLiY4zUvTXREr13N3UZZt7EIgblPmnfQNOKBLcGPdmDRtnN1YN8X4LwTJ35cXvtY6jRirt28jyUhebz6GdGVTFR5MmJlE4Q"

@pytest.fixture(scope="session")
def auth_headers():
    return {
        "Authorization": f"Bearer {ACCESS_TOKEN}"
    }