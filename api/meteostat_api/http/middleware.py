"""
Middleware of the HTTP API
"""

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
