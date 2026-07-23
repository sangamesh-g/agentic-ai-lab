from fastapi import APIRouter, Depends
import time
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from db.session import get_db
from core.state import state
from schemas.auth import UserContext
from domain.repositories.service import RepositoryService

from evaluation.runner import EvaluationRunner
from evaluation.schemas import (
    EvaluationRequest,
    EvaluationResponse,
)
from components.context.schemas import (
    RetrievedContext,ContextChunk
)

from pipelines.hybrid.pipeline import HybridPipeline
from pipelines.hybrid.schemas import PipelineResult
import logging

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


@router.post(
    "",
    response_model=EvaluationResponse,
)
async def evaluate(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserContext = Depends(
        get_current_user,
    ),
):

    await RepositoryService(
        db,
        state.qdrant,
        state.embedding_model
    ).validate_repository_access(
        repository_id=request.repository_id,
        user_id=current_user.user_id,
    )

    hybrid_pipeline = HybridPipeline(
        db=db,
        llm_service=state.llm,
        embedding_model=state.embedding_model,
        encoder_model=state.cross_encoder_model,
        client=state.qdrant,
    )

    pipeline_result = await hybrid_pipeline.run(
        repository_id=request.repository_id,
        question=request.question,
        top_k=request.top_k,
    )

    # pipeline_result=PipelineResult(
    #     answer= "MongoDB is configured in the project using environment variables and `pymongo.MongoClient`.\n\nHere's how it's set up:\n\n1.  **Settings Retrieval**: In `studenttribe/settings.py`, the MongoDB connection URI and database name are loaded from environment variables:\n    *   `MONGO_URI = os.getenv(\"MONGO_URI\")`\n    *   `MONGO_DB = os.getenv(\"MONGO_DB\")`\n\n2.  **Client Initialization**:\n    *   Both `account/mongo_client.py` and `manager/mongo_client.py` import `MongoClient` from `pymongo` and `settings` from `django.conf`.\n    *   They then initialize a MongoDB client and select the database using the retrieved settings:\n        ```python\n        # account/mongo_client.py and manager/mongo_client.py\n        from pymongo import MongoClient\n        from django.conf import settings\n        client = MongoClient(settings.MONGO_URI)\n        db = client[settings.MONGO_DB]\n        ```\n    *   The `db` object, representing the connected MongoDB database, is then used throughout the application for database operations.\n\n3.  **Usage Examples**:\n    *   In `account/models.py`, the `create_user_profile` function uses `db.users.find_one` to check for existing users and `db.users.insert_one` to create new ones.\n    *   In `account/views.py`, the `send_otp` function uses `db.users.find_one` to search for users by phone number.\n    *   In `manager/analytics_views.py`, the `delete_invoice` function uses `db.invoices.delete_one` to remove an invoice.",
    #     context=RetrievedContext(
    #         chunks=[
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=389,
    #                 chunk_id=1190,
    #                 file_path='account/email_utils.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=56,
    #                 content='import requests\nfrom django.conf import settings\nfrom django.core.exceptions import ImproperlyConfigured\nfrom django.http import JsonResponse\nfrom django.shortcuts import redirect, render\nfrom account.models import *\nfrom account.views import *\nimport requests\nfrom django.template.loader import render_to_string'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=391,
    #                 chunk_id=1207,
    #                 file_path='account/models.py',
    #                 qualified_name='create_user_profile',
    #                 chunk_type='FUNCTION',
    #                 start_line=143,
    #                 end_line=230,
    #                 content='@receiver(post_save, sender=User)\ndef create_user_profile(sender, instance, created, **kwargs):\n    if created:\n        # Create Django Profile first\n        profile = Profile.objects.create(user=instance)\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=392,
    #                 chunk_id=1242,
    #                 file_path='account/mongo_client.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=2,
    #                 end_line=6,
    #                 content='from pymongo import MongoClient\nfrom django.conf import settings\nclient = MongoClient(settings.MONGO_URI)\ndb = client[settings.MONGO_DB]'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=399,
    #                 chunk_id=1290,
    #                 file_path='account/views.py',
    #                 qualified_name='send_otp',
    #                 chunk_type='FUNCTION',
    #                 start_line=475,
    #                 end_line=596,
    #                 content='@csrf_exempt\n@require_http_methods(["POST"])\ndef send_otp(request):\n    """Send OTP to phone number with proper tracking and cooldown"""\n    try:\n        data = json.loads(request.body)\n        phone_number = data.get("phone_number", "").strip()\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=414,
    #                 chunk_id=1597,
    #                 file_path='manager/analytics_views.py',
    #                 qualified_name='delete_invoice',
    #                 chunk_type='FUNCTION',
    #                 start_line=1074,
    #                 end_line=1085,
    #                 content='def delete_invoice(request, invoice_id):\n    """Delete an invoice by its MongoDB ID."""\n    try:\n        result = db.invoices.delete_one({"_id": ObjectId(invoice_id)})\n        ...'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=418,
    #                 chunk_id=1655,
    #                 file_path='manager/mongo_client.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=2,
    #                 end_line=6,
    #                 content='from pymongo import MongoClient\nfrom django.conf import settings\nclient = MongoClient(settings.MONGO_URI)\ndb = client[settings.MONGO_DB]'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=570,
    #                 chunk_id=1755,
    #                 file_path='studenttribe/asgi.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=16,
    #                 content='"""\nASGI config for lms project.\n"""\nimport os\nfrom django.core.asgi import get_asgi_application\napplication = get_asgi_application()'
    #             ),
    #             ContextChunk(
    #                 repository_id=1,
    #                 document_id=572,
    #                 chunk_id=1759,
    #                 file_path='studenttribe/settings.py',
    #                 qualified_name='__module__',
    #                 chunk_type='MODULE',
    #                 start_line=1,
    #                 end_line=288,
    #                 content='"""\nDjango settings for lms project.\n"""\nimport os\nfrom pathlib import Path\nfrom dotenv import load_dotenv\nMONGO_URI = os.getenv("MONGO_URI")\nMONGO_DB = os.getenv("MONGO_DB")\n...'
    #             )
    #         ]
    #     )
    # )

    evaluation_runner = EvaluationRunner(
        llm=state.llm,
        embedding_model=state.embedding_model,
    )

    start_time = time.perf_counter()

    metrics = await evaluation_runner.evaluate(
        question=request.question,
        ground_truth=request.ground_truth,
        pipeline_result=pipeline_result,
    )

    logger.info(
        f"Evaluation completed in {time.perf_counter() - start_time:.2f} seconds"
    )

    return EvaluationResponse(
        pipeline_result=pipeline_result,
        metrics=metrics,
    )