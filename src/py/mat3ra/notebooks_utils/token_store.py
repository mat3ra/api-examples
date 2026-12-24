"""Persist OIDC tokens across notebook kernels.

Switches storage between file (Python) and IndexedDB (Pyodide).
"""

from typing import Optional

from mat3ra.api_client.tools.auth.token import add_token_to_cache, get_token_from_cache

from .primitive.environment import is_pyodide_environment

if is_pyodide_environment():
    from .pyodide.api.token_store import read_token_cache, write_token_cache
else:
    from mat3ra.api_client.tools.auth.token import read_token_cache, write_token_cache  # type: ignore[no-redef]


async def save_token(oidc_url: str, token_data: dict) -> None:
    cache = await read_token_cache()
    add_token_to_cache(cache, oidc_url, token_data)
    await write_token_cache(cache)


async def load_token(oidc_url: str) -> Optional[dict]:
    return get_token_from_cache(await read_token_cache(), oidc_url)


async def delete_token(oidc_url: str) -> None:
    cache = await read_token_cache()
    cache.pop(oidc_url, None)
    await write_token_cache(cache)
