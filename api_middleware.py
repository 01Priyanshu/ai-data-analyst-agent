import asyncio
import logging
from threading import BoundedSemaphore
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

logger = logging.getLogger("analyst.api")


class APIProtectionMiddleware:
    """Limit request bodies and concurrent analytical requests."""

    def __init__(
        self,
        app,
        max_body_bytes=11 * 1024 * 1024,
        max_concurrent=2,
    ):
        if max_body_bytes < 1 or max_concurrent < 1:
            raise ValueError(
                "Middleware limits must be positive."
            )

        self.app = app
        self.max_body_bytes = max_body_bytes
        self.slots = BoundedSemaphore(max_concurrent)

    async def __call__(
        self,
        scope,
        receive,
        send,
    ):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid4().hex
        started = perf_counter()
        status_code = 500
        acquired = False

        async def protected_send(message):
            nonlocal status_code

            if message["type"] == "http.response.start":
                status_code = message["status"]

                headers = MutableHeaders(
                    scope=message
                )

                headers["X-Request-ID"] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Cache-Control"] = "no-store"

            await send(message)

        async def reject(code, detail):
            response = JSONResponse(
                status_code=code,
                content={"detail": detail},
            )

            await response(
                scope,
                receive,
                protected_send,
            )

        try:
            if scope["method"] not in {
                "POST",
                "PUT",
                "PATCH",
            }:
                await self.app(
                    scope,
                    receive,
                    protected_send,
                )
                return

            headers = dict(scope["headers"])
            content_length = headers.get(
                b"content-length"
            )

            if content_length is not None:
                if not content_length.isdigit():
                    await reject(
                        400,
                        "Invalid request length.",
                    )
                    return

                if int(content_length) > self.max_body_bytes:
                    await reject(
                        413,
                        "Request body is too large.",
                    )
                    return

            acquired = self.slots.acquire(
                blocking=False
            )

            if not acquired:
                await reject(
                    503,
                    "Server is busy. Please try again later.",
                )
                return

            body = bytearray()

            try:
                async with asyncio.timeout(30):
                    while True:
                        message = await receive()

                        if message["type"] == "http.disconnect":
                            return

                        chunk = message.get(
                            "body",
                            b"",
                        )

                        if (
                            len(body) + len(chunk)
                            > self.max_body_bytes
                        ):
                            await reject(
                                413,
                                "Request body is too large.",
                            )
                            return

                        body.extend(chunk)

                        if not message.get("more_body", False):
                            break

            except TimeoutError:
                await reject(
                    408,
                    "Request upload timed out.",
                )
                return

            replayed = False

            async def replay_receive():
                nonlocal replayed

                if not replayed:
                    replayed = True

                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False,
                    }

                return await receive()

            await self.app(
                scope,
                replay_receive,
                protected_send,
            )

        finally:
            if acquired:
                self.slots.release()

            elapsed_ms = (
                perf_counter() - started
            ) * 1000

            logger.info(
                "request_id=%s method=%s status=%s "
                "latency_ms=%.2f",
                request_id,
                scope["method"],
                status_code,
                elapsed_ms,
            )