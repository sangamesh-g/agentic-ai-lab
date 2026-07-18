import numpy as np
from sentence_transformers import SentenceTransformer

from utils.measure import measure_time


class EmbeddingService:

    def __init__(
        self,
        embedding_model: SentenceTransformer,
    ):
        self._model = embedding_model

    @measure_time("EmbeddingService.embed")
    def embed(
        self,
        texts: list[str],
    ) -> np.ndarray:
        """
        Generate normalized embeddings for multiple texts.
        """

        return self._model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

    @staticmethod
    def cosine(
        embedding_a: np.ndarray,
        embedding_b: np.ndarray,
    ) -> float:
        """
        Cosine similarity between two normalized embeddings.
        """

        return float(np.dot(embedding_a, embedding_b))

    def semantic_similarity(
        self,
        text_a: str,
        text_b: str,
    ) -> float:
        """
        Semantic similarity between two texts.
        """

        embeddings = self.embed(
            [
                text_a,
                text_b,
            ]
        )

        return self.cosine(
            embeddings[0],
            embeddings[1],
        )

    def batch_similarity(
        self,
        query: str,
        texts: list[str],
    ) -> list[float]:
        """
        Compute similarity between one query and many texts.
        """

        embeddings = self.embed(
            [
                query,
                *texts,
            ]
        )

        query_embedding = embeddings[0]

        return [
            self.cosine(
                query_embedding,
                embedding,
            )
            for embedding in embeddings[1:]
        ]