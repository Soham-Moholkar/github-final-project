import json

import httpx


async def read_body(response: httpx.Response, limit: int) -> bytes:
    """Read a bounded reply from a client that requested identity encoding."""
    if response.headers.get("content-encoding", "identity").lower() != "identity":
        raise ValueError("Provider sent an unsupported content encoding.")
    body = bytearray()
    async for chunk in response.aiter_bytes():
        if len(body) + len(chunk) > limit:
            raise ValueError("Provider response exceeded its size limit.")
        body.extend(chunk)
    return bytes(body)


async def read_json(response: httpx.Response, limit: int) -> dict:
    value = json.loads(await read_body(response, limit))
    if not isinstance(value, dict):
        raise ValueError("Provider returned an invalid response.")
    return value
