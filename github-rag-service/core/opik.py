from opik import Opik

from core.config import settings

opik = Opik(
    api_key=settings.opik_api_key,
    workspace=settings.opik_workspace,
    project_name=settings.opik_project_name,
    batching=False,  # Disable batching for immediate trace sending
)

# opik configure
# setup api key
