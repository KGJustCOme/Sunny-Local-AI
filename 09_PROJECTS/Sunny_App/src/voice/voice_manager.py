
class VoiceManager:

    def __init__(self, recognition, synthesis):
        self.recognition = recognition
        self.synthesis = synthesis

    def listen_from_file(self, audio_path):
        return self.recognition.transcribe(audio_path)

    def speak_to_file(self, text, output_path):
        return self.synthesis.synthesize(
            text,
            output_path
        )
