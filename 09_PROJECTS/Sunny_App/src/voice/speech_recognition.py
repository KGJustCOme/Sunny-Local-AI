
from pathlib import Path


class SpeechRecognition:

    def __init__(self, model_path, device="cpu"):
        self.model_path = Path(model_path)
        self.device = device
        self.model = None

    def load_model(self):
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"No se encuentra el modelo Whisper: {self.model_path}"
            )

        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise RuntimeError(
                "Falta instalar faster-whisper en este equipo."
            ) from error

        self.model = WhisperModel(
            str(self.model_path),
            device=self.device,
            compute_type="int8",
            local_files_only=True
        )

    def transcribe(self, audio_path):
        if self.model is None:
            self.load_model()

        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(
                f"No se encuentra el audio: {audio_path}"
            )

        segments, information = self.model.transcribe(
            str(audio_path),
            language="es",
            beam_size=5,
            vad_filter=True
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        )

        return text.strip()
