import re


_CAMEL_CASE = re.compile(
    r"(?<!^)(?=[A-Z])"
)


def normalize_identifier(
    query: str,
) -> list[str]:
    """
    Generate normalized query variants suitable for
    code retrieval.

    Returned variants preserve order while removing
    duplicates.
    """

    variants: list[str] = []

    query = query.strip()

    if not query:
        return variants

    variants.append(query)

    #
    # camelCase -> camel Case
    #
    camel = _CAMEL_CASE.sub(
        " ",
        query,
    )

    variants.append(camel)

    #
    # camel Case -> snake_case
    #
    snake = "_".join(
        camel.split()
    )

    variants.append(snake)

    #
    # snake_case -> spaces
    #
    variants.append(
        query.replace("_", " ")
    )

    #
    # kebab-case -> spaces
    #
    variants.append(
        query.replace("-", " ")
    )

    #
    # lowercase versions
    #
    variants.extend(
        variant.lower()
        for variant in list(variants)
    )

    #
    # remove duplicates preserving order
    #
    seen = set()

    normalized = []

    for variant in variants:

        variant = variant.strip()

        if (
            not variant
            or variant in seen
        ):
            continue

        seen.add(variant)

        normalized.append(
            variant
        )

    return normalized