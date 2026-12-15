
import tempfile
from pathlib import Path

from PySide6.QtCore import QThread, Signal


class VoiceWorker(QThread):
    result_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, mode, settings, text=""):
        super().__init__()

        self.mode = mode
        self.settings = settings
        self.text = text

    def run(self):
        try:
            from voice.audio_io import AudioIO
            from voice.speech_recognition import SpeechRecognition
            from voice.speech_synthesis import SpeechSynthesis
            from voice.voice_manager import VoiceManager

            backup_dir = (
                Path(__file__).resolve().parents[4]
                / "12_BACKUPS"
            )
            backup_dir.mkdir(parents=True, exist_ok=True)

            voice_settings = self.settings

            if self.mode == "listen":
                whisper_path = voice_settings.get(
                    "whisper_model_path", ""
                )

                if not whisper_path:
                    raise RuntimeError(
                        "No has configurado el modelo local de Whisper."
                    )

                if not Path(whisper_path).exists():
                    raise RuntimeError(
                        "No encuentro la carpeta del modelo Whisper."
                    )

                recognition = SpeechRecognition(
                    model_path=whisper_path,
                    device="cpu"
                )

                manager = VoiceManager(
                    recognition=recognition,
                    synthesis=None,
                    audio_io=AudioIO()
                )

                with tempfile.NamedTemporaryFile(
                    suffix=".wav",
                    dir=backup_dir,
                    delete=False
                ) as temporary:
                    audio_path = Path(temporary.name)

                try:
                    duration = int(
                        voice_settings.get("record_seconds", 5)
                    )

                    result = manager.record_and_transcribe(
                        audio_path,
                        duration=duration
                    )

                    if not result.strip():
                        raise RuntimeError(
                            "No he podido reconocer ninguna voz. "
                            "Inténtalo de nuevo."
                        )

                    self.result_ready.emit(result.strip())

                finally:
                    audio_path.unlink(missing_ok=True)

            elif self.mode == "speak":
                executable = voice_settings.get(
                    "piper_executable", ""
                )
                model_path = voice_settings.get(
                    "piper_model_path", ""
                )

                if not executable or not model_path:
                    return

                if not Path(executable).exists():
                    raise RuntimeError(
                        "No encuentro el ejecutable de Piper."
                    )

                if not Path(model_path).exists():
                    raise RuntimeError(
                        "No encuentro el modelo de voz de Piper."
                    )

                synthesis = SpeechSynthesis(
                    executable=executable,
                    model_path=model_path
                )

                manager = VoiceManager(
                    recognition=None,
                    synthesis=synthesis,
                    audio_io=AudioIO()
                )

                with tempfile.NamedTemporaryFile(
                    suffix=".wav",
                    dir=backup_dir,
                    delete=False
                ) as temporary:
                    audio_path = Path(temporary.name)

                try:
                    manager.speak(self.text, audio_path)
                finally:
                    audio_path.unlink(missing_ok=True)

            else:
                raise RuntimeError(
                    "Tipo de tarea de voz desconocido."
                )

        except Exception as error:
            self.error_occurred.emit(str(error))
