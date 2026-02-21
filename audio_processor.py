import os
import tempfile
from pydub import AudioSegment
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if GROQ_API_KEY:
    groq_client = Groq(api_key=GROQ_API_KEY)
else:
    groq_client = None


class AudioProcessor:
    def __init__(self):
        self.accumulated_audio = None

    def frame_callback(self, frame):
        """
        Pushes raw audio frames into our accumulated buffer.
        """
        # Convert av.AudioFrame -> pydub AudioSegment
        audio_segment = AudioSegment(
            data=frame.to_ndarray().tobytes(),
            sample_width=frame.format.bytes,
            frame_rate=frame.sample_rate,
            channels=len(frame.layout.channels)
        )

        if self.accumulated_audio is None:
            self.accumulated_audio = audio_segment
        else:
            self.accumulated_audio += audio_segment

        return frame

    def process_full_audio(self) -> str:
        """
        Exports the entire AudioSegment to Groq Whisper and returns the complete text.
        """
        if not groq_client:
            return "[API KEY ERROR: Unable to Transcribe]"
            
        if self.accumulated_audio is None:
            return "No audio was recorded."

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
            self.accumulated_audio.export(temp_wav.name, format="wav")
            
            try:
                with open(temp_wav.name, "rb") as audio_file:
                    transcription = groq_client.audio.transcriptions.create(
                        file=(temp_wav.name, audio_file.read()),
                        model="whisper-large-v3",
                        prompt="A technical presentation or coding interview.",
                        response_format="text",
                        language="en"
                    )
                
                text = str(transcription).strip()
                return text

            except Exception as e:
                print(f"STT Error: {e}")
                return f"Error during transcription: {e}"
            finally:
                os.remove(temp_wav.name)
