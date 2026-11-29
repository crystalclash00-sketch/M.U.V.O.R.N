import httpx

from ..config import Settings


class OllamaProvider:
    """Keyless adapter for an Ollama server reachable by the API service."""

    def __init__(self, settings: Settings):
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model
        self.timeout = settings.model_timeout_seconds

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    async def ready(self) -> bool:
        if not self.configured:
            return False
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                models = response.json().get("models", [])
                return any(item.get("name", "").split(":")[0] == self.model.split(":")[0] for item in models)
        except (httpx.HTTPError, ValueError, TypeError):
            return False

    async def generate(self, message: str) -> str:
        if not self.configured:
            raise RuntimeError("MU_OLLAMA_BASE_URL is not configured on the server.")
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": message}],
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()
            answer = data.get("message", {}).get("content", "").strip()
            if not answer:
                raise RuntimeError("The model returned an empty response.")
            return answer
