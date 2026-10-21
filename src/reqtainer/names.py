"""Package-name helpers."""

import re

_SEPARATORS = re.compile(r"[-_.]+")


def normalize(name: str) -> str:
    """PEP 503 normalisation: lowercase, and runs of '-', '_', '.' become '-'.

    Used on both sides of the comparison, so "Typing_Extensions" (declared)
    and "typing_extensions" (imported) are treated as the same name.
    """
    return _SEPARATORS.sub("-", name).lower()
