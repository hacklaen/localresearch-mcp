from typing import Protocol
import httpx
from ..models import Doc

class Source(Protocol):
    name: str
    async def search(self, client: httpx.AsyncClient, query: str, *, recent: bool = False, limit: int = 10,
                     warnings: list[str] | None = None) -> list[Doc]: ...
