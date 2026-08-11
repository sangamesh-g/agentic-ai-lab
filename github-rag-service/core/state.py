class AppState:
    embedding_model = None
    qdrant = None
    cross_encoder_model = None
    llm = None
    cache = None
    tracing = None
    code_parser = None
    checkpointer = None




state = AppState()
# A place to store runtime application state that is created after the application starts.

# even if it empty,Python allows adding attributes dynamically: