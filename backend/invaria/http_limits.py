"""Enforce actual streamed bytes before Starlette spools multipart uploads."""

import asyncio
import time

from starlette.formparsers import MultiPartException
from starlette.responses import JSONResponse

from .config import settings


class RequestLimits:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers", []))
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            return await JSONResponse({"detail": "Invalid content length."}, status_code=400)(scope, receive, send)
        if declared > settings.max_request_bytes:
            return await JSONResponse({"detail": "Request exceeds 27 MB limit."}, status_code=413)(scope, receive, send)
        size = 0
        deadline = time.monotonic() + settings.request_body_timeout
        failure = None

        async def bounded_receive():
            nonlocal size, failure
            try:
                message = await asyncio.wait_for(receive(), timeout=max(0.001, deadline - time.monotonic()))
            except TimeoutError:
                failure = (408, "Request body timed out.")
                raise MultiPartException(failure[1]) from None
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > settings.max_request_bytes:
                    failure = (413, "Request exceeds 27 MB limit.")
                    raise MultiPartException(failure[1])
            return message

        async def guarded_send(message):
            if failure is None:
                await send(message)

        try:
            await self.app(scope, bounded_receive, guarded_send)
        except MultiPartException:
            if failure is None:
                raise
        if failure:
            await JSONResponse({"detail": failure[1]}, status_code=failure[0])(scope, receive, send)
