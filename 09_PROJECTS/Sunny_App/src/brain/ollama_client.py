
import json
import urllib.request
import urllib.error


class OllamaClient:

    def __init__(
        self,
        host="http://127.0.0.1:11434",
        model=""
    ):
        self.host = host.rstrip("/")
        self.model = model

    def is_available(self):
        try:
            request = urllib.request.Request(
                f"{self.host}/api/tags"
            )

            with urllib.request.urlopen(request, timeout=3) as response:
                return response.status == 200

        except (urllib.error.URLError, TimeoutError, OSError):
            return False

    def get_models(self):
        try:
            request = urllib.request.Request(
                f"{self.host}/api/tags"
            )

            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.loads(response.read())

            return [
                model["name"]
                for model in result.get("models", [])
            ]

        except (urllib.error.URLError, TimeoutError, OSError):
            return []

    def chat(self, message, history=None, system_prompt=""):
        if not self.model:
            raise RuntimeError(
                "Todavía no hay ningún modelo configurado."
            )

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        # Mantener ?nicamente los 20 mensajes m?s recientes.
        recent_history = (history or [])[-20:]
        messages.extend(recent_history)

        messages.append({
            "role": "user",
            "content": message
        })

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.loads(response.read())

            return result["message"]["content"]

        except urllib.error.HTTPError as error:
            raise RuntimeError(
                f"Error de Ollama: HTTP {error.code}"
            ) from error

        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise RuntimeError(
                f"No se pudo conectar con Ollama: {error}"
            ) from error

