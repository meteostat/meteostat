"""
Middleware of the HTTP API
"""

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class HeadMiddleware:
    """
    Answer HEAD requests like GET requests, but without a body

    FastAPI's GET routes don't support HEAD, unlike Starlette's. The MCP
    server has its own methods and is left out.
    """

    def __init__(self, app: ASGIApp, mcp_path: str) -> None:
        self.app = app
        self.mcp_path = mcp_path

    def _applies(self, scope: Scope) -> bool:
        if scope["type"] != "http" or scope["method"] != "HEAD":
            return False
        path: str = scope["path"]
        return path != self.mcp_path and not path.startswith(f"{self.mcp_path}/")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not self._applies(scope):
            await self.app(scope, receive, send)
            return

        async def send_without_body(message: Message) -> None:
            if message["type"] == "http.response.body":
                message = {**message, "body": b""}
            await send(message)

        await self.app(dict(scope, method="GET"), receive, send_without_body)


def _matches(if_none_match: str, etag: str) -> bool:
    """
    Weak comparison of an ``If-None-Match`` header with an ETag
    """
    candidates = [value.strip() for value in if_none_match.split(",")]
    return "*" in candidates or etag.removeprefix("W/") in (
        value.removeprefix("W/") for value in candidates
    )


class ConditionalMiddleware:
    """
    Answer with 304 and no body if the client already has the response

    Applies to successful GET responses with an ``ETag``.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "GET":
            await self.app(scope, receive, send)
            return
        if_none_match = ",".join(Headers(scope=scope).getlist("if-none-match"))
        if not if_none_match:
            await self.app(scope, receive, send)
            return

        not_modified = False

        async def send_conditional(message: Message) -> None:
            nonlocal not_modified
            if message["type"] == "http.response.start" and message["status"] == 200:
                headers = MutableHeaders(raw=list(message["headers"]))
                etag = headers.get("etag")
                if etag and _matches(if_none_match, etag):
                    not_modified = True
                    del headers["content-length"]
                    del headers["content-type"]
                    message = {**message, "status": 304, "headers": headers.raw}
            elif message["type"] == "http.response.body" and not_modified:
                message = {**message, "body": b""}
            await send(message)

        await self.app(scope, receive, send_conditional)
