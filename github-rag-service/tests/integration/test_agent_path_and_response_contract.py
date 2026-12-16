from pathlib import Path

from langchain_core.messages import AIMessage

from components.agents.planner.schemas import PlannerResponse
from components.tools.filesystem.tool import create_filesystem_tools
from core.llm import LLMService

CLONE_PATH = Path("storage/repositories/user_123/sangamesh-g_mediQWIK-version-2.0")


def test_read_file_resolves_repository_relative_path():
    """The LLM sends a relative path; the tool adds the clone path."""
    assert (CLONE_PATH / "appointments/views.py").is_file()

    read_file = create_filesystem_tools(
        CLONE_PATH,
        readonly=True,
    )[0]

    content = read_file.invoke({"request": {"path": "appointments/views.py"}})

    assert "Error: File not found" not in content
    assert content.strip()


def test_planner_response_accepts_fenced_json_and_task_prefixes():
    message = AIMessage(
        content="""```json
{
  "tasks": [{
    "id": "task-1",
    "title": "Add Redis dependency",
    "description": "Add the Redis package.",
    "priority": 1,
    "status": "pending",
    "files": ["requirements.txt"],
    "qualified_names": []
  }],
  "next_task_id": "task-1",
  "completed": false
}
```"""
    )

    response = PlannerResponse.model_validate_json(LLMService.extract_text(message))

    assert response.tasks[0].id == 1
    assert response.next_task_id == 1
    assert response.summary == ""
    assert response.reason == ""
