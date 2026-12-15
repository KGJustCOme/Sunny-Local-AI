
import wave
from pathlib import Path


class AudioIO:

    def __init__(self, sample_rate=16000, channels=1):
        self.sample_rate = sample_rate
        self.channels = channels

    def record(self, output_path, duration=5):
        try:
            import sounddevice as sd
        except ImportError as error:
            raise RuntimeError(
                "Falta instalar sounddevice para utilizar el micrófono."
            ) from error

        if duration <= 0:
            raise ValueError("La duración debe ser mayor que cero.")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            audio = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="int16"
            )
            sd.wait()

            with wave.open(str(output_path), "wb") as file:
                file.setnchannels(self.channels)
                file.setsampwidth(2)
                file.setframerate(self.sample_rate)
                file.writeframes(audio.tobytes())

        except Exception as error:
            raise RuntimeError(
                f"No se pudo grabar desde el micrófono: {error}"
            ) from error

        return output_path

    def play(self, audio_path):
        import winsound

        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(
                f"No se encuentra el audio: {audio_path}"
            )

        try:
            winsound.PlaySound(
                str(audio_path),
                winsound.SND_FILENAME
            )
        except RuntimeError as error:
            raise RuntimeError(
                f"No se pudo reproducir el audio: {error}"
            ) from error
