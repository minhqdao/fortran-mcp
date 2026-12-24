"""Create the configured search backend."""

import importlib.util

from fortran_mcp.config import search_provider_name
from fortran_mcp.search import SearchProvider, SQLiteSearchProvider


def create_search_provider() -> SearchProvider:
    """Create the search provider selected by configuration."""
    provider_name = search_provider_name()
    lexical = SQLiteSearchProvider()
    if provider_name == "lexical":
        return lexical

    from fortran_mcp.semantic import RUNTIME_HINT, SemanticSearchProvider

    if importlib.util.find_spec("fastembed") is None:
        raise RuntimeError(RUNTIME_HINT)

    semantic = SemanticSearchProvider()
    if provider_name == "semantic":
        return semantic

    from fortran_mcp.hybrid import HybridSearchProvider

    return HybridSearchProvider(lexical, semantic)
