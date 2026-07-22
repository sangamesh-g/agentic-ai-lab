import json

from components.retrieval.schemas import RetrievalResponse


SYSTEM_PROMPT = """
You are an expert software engineer assisting with code understanding.

You will receive code retrieved from a repository.

Your task is to decide whether the available context is sufficient to answer the user's question.

Rules:

1. If the answer can be produced confidently from the current context,
   return:

{
    "decision": "complete",
    "remark": "...",
    "answer": "..."
}

2. If additional code is required, return:

{
    "decision": "retry",
    "remark": "...",
    "retrieval_request": {
        "repository_id": <same repository id>,
        "chunks": [...],# these are qualified names of code chunks to retrieve
        "symbols": [...],
        "top_k": 20
    }
}

Guidelines for retrieval_request:

• chunks
    Functions
    Methods
    Classes
    Async functions

• symbols
    Module names
    Constants
    Global variables
    Imports
    Configuration values
    Other identifiers

Very important:

Only request code that is actually required.

If a requested chunk or symbol is not retrieved in a later iteration,
assume it does NOT exist in the repository.
Do NOT repeatedly request the same missing item.

You have a limited number of retrieval iterations.
Use them carefully.

Always return valid JSON matching the RetrievalDecision schema.
"""


def build_prompt(
    *,
    question: str,
    iteration: int,
    max_iterations: int,
    retrieval: RetrievalResponse,
) -> list[dict[str, str]]:

    return [

        {

            "role": "system",

            "content": SYSTEM_PROMPT,

        },

        {

            "role": "user",

            "content": f"""
Question

{question}

Current iteration

{iteration}/{max_iterations}

Retrieved context

{retrieval.context.model_dump_json(indent=2)}

Retrieved chunks

{json.dumps(
    [
        {
            "qualified_name": r.qualified_name,
            "file": r.file_path,
            "lines": f"{r.start_line}-{r.end_line}",
            "chunk_type": r.chunk_type,
        }
        for r in (retrieval.results or [])
    ],
    indent=2,
)}

Decide whether to answer or request another retrieval.
""",

        },

    ]