
import subprocess
from pathlib import Path


class SpeechSynthesis:

    def __init__(self, executable, model_path):
        self.executable = str(executable)
        self.model_path = Path(model_path)

    def synthesize(self, text, output_path):
        if not text.strip():
            raise ValueError("No hay texto para convertir en voz.")

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"No se encuentra la voz Piper: {self.model_path}"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        command = [
            self.executable,
            "--model", str(self.model_path),
            "--output_file", str(output_path)
        ]

        try:
            subprocess.run(
                command,
                input=text,
                text=True,
                capture_output=True,
                check=True,
                timeout=120
            )
        except FileNotFoundError as error:
            raise RuntimeError(
                "No se encuentra el ejecutable de Piper."
            ) from error
        except subprocess.CalledProcessError as error:
            raise RuntimeError(
                f"Error generando voz: {error.stderr}"
            ) from error

        return output_path
