"""
Speech Recognition Module
Converts user's Tamil voice input to text using OpenAI Whisper.
"""

import sys
import tempfile
from pathlib import Path
from typing import Dict

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import MODELS


class SpeechRecognizer:
    """
    Speech-to-text using OpenAI Whisper.
    Handles audio as file paths or raw numpy arrays (from Gradio).
    Falls back gracefully if the model cannot be loaded.
    """

    def __init__(self):
        """Load the Whisper model specified in config."""
        print("Loading speech recognition model (Whisper)...")

        self.model = None
        self.model_loaded = False

        try:
            import torch
            import whisper

            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            model_size = MODELS["whisper"]   # "medium" by default

            self.model = whisper.load_model(model_size, device=self.device)
            self.model_loaded = True
            print(f"✅ Whisper '{model_size}' loaded on {self.device}!")

        except Exception as e:
            print(f"⚠️ Could not load Whisper: {e}")
            print("Transcription will be unavailable.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def transcribe(self, audio_path: str, language: str = "ta") -> Dict:
        """
        Transcribe an audio file to text.

        Args:
            audio_path: Path to WAV/MP3 audio file
            language: Language code ("ta" for Tamil, "en" for English)

        Returns:
            Dict with keys: text (str), language (str), segments (list)
        """
        if not self.model_loaded:
            return {"text": "", "language": language, "error": "Whisper not loaded"}

        try:
            result = self.model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                fp16=(self.device == "cuda"),
                verbose=False
            )

            return {
                "text": result["text"].strip(),
                "language": result.get("language", language),
                "segments": result.get("segments", [])
            }

        except Exception as e:
            print(f"❌ Transcription error: {e}")
            return {"text": "", "language": language, "error": str(e)}

    def transcribe_from_numpy(
        self,
        sample_rate: int,
        audio_data,
        language: str = "ta"
    ) -> Dict:
        """
        Transcribe audio provided as a numpy array (Gradio microphone output).

        Args:
            sample_rate: Audio sample rate in Hz
            audio_data: Numpy array of audio samples
            language: Language code

        Returns:
            Transcription result dict
        """
        try:
            import soundfile as sf
            import numpy as np

            # Normalise float32 if needed
            if audio_data.dtype != "float32":
                audio_data = audio_data.astype("float32")
                max_val = np.iinfo(np.int16).max
                audio_data = audio_data / max_val

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                sf.write(tmp.name, audio_data, sample_rate)
                tmp_path = tmp.name

            result = self.transcribe(tmp_path, language)
            Path(tmp_path).unlink(missing_ok=True)
            return result

        except Exception as e:
            return {"text": "", "language": language, "error": str(e)}

    def is_ready(self) -> bool:
        """Return True if Whisper model is loaded and ready."""
        return self.model_loaded


# Quick test
if __name__ == "__main__":
    recognizer = SpeechRecognizer()
    test_audio = "voices/abi.mp3"
    if Path(test_audio).exists() and recognizer.is_ready():
        result = recognizer.transcribe(test_audio)
        print(f"✅ Transcription: {result['text']}")
    else:
        print("⚠️ No test audio found or Whisper not ready.")
