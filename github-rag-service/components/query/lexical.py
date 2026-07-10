import re


#
# Question words that are rarely useful for
# lexical code search.
#
QUESTION_WORDS = {

    "a",
    "an",
    "the",

    "what",
    "where",
    "when",
    "which",
    "who",
    "whose",
    "whom",
    "why",
    "how",

    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",

    "do",
    "does",
    "did",

    "can",
    "could",
    "should",
    "would",
    "will",

    "explain",
    "describe",
    "show",
    "tell",
    "find",
    "give",
    "list",

    "about",
    "using",
    "used",
    "with",
    "without",
    "into",
    "from",
    "for",
    "of",
    "to",
    "in",
    "on",
    "at",
    "by",

    "me",
    "my",

}


_IDENTIFIER_PATTERN = re.compile(
    r"[A-Za-z_][A-Za-z0-9_]*"
)


def extract_search_terms(
    query: str,
) -> list[str]:
    """
    Extract useful lexical search terms.

    Examples
    --------

    Explain university module

        -> ["university"]

    Where is JWT created?

        -> ["JWT", "created"]

    Explain UserService login

        -> ["UserService", "login"]
    """

    terms: list[str] = []

    seen: set[str] = set()

    for word in _IDENTIFIER_PATTERN.findall(
        query,
    ):

        lower = word.lower()

        if lower in QUESTION_WORDS:
            continue

        #
        # Ignore tiny words like:
        #
        # if
        # to
        # in
        #
        if len(word) < 3:
            continue

        if lower in seen:
            continue

        seen.add(lower)

        terms.append(word)

    return terms


def build_sparse_query(
    query: str,
) -> str:
    """
    Convert a natural-language question into
    a PostgreSQL full-text query.
    """

    return " ".join(
        extract_search_terms(query)
    )