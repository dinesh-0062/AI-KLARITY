import httpx
from fastapi import HTTPException

from app.core.config import settings


async def run_in_sandbox(language: str, source: str, test_cases: list[dict]) -> dict:
    """Send code to the network-disabled runner over its private Unix socket."""
    transport = httpx.AsyncHTTPTransport(uds=settings.SANDBOX_SOCKET_PATH)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://coding-sandbox", timeout=60.0) as client:
            response = await client.post("/execute", json={"language": language, "source": source, "tests": test_cases})
    except (httpx.HTTPError, OSError, AttributeError, NotImplementedError):
        raise HTTPException(503, "Isolated coding runner is unavailable. Start the sandbox service and retry.") from None
    if response.status_code == 429:
        raise HTTPException(429, "Coding runner is busy; retry shortly.")
    if response.status_code >= 400:
        raise HTTPException(422, "Submission could not be executed by the isolated runner.")
    return response.json()
