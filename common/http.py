from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request


@asynccontextmanager
async def http_lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(10, connect=2)) as client:
        app.state.client = client
        yield


async def call_service(
    request: Request,
    service: str,
    method: str,
    url: str,
    **kwargs,
) -> httpx.Response:
    try:
        response = await request.app.state.client.request(method, url, **kwargs)
    except httpx.TimeoutException as exc:
        raise HTTPException(504, f"{service}: превышено время ожидания") from exc
    except httpx.RequestError as exc:
        raise HTTPException(503, f"{service}: сервис недоступен") from exc
    if response.status_code in {404, 413, 422, 503, 504}:
        raise HTTPException(response.status_code, response.json()["detail"])
    if response.is_error:
        raise HTTPException(502, f"{service}: ошибка обработки запроса")
    return response
