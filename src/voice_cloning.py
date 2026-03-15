"""
Voice Cloning Module
Handles text-to-speech using XTTS-v2 in Periyappa's cloned voice.
Applies speaking-style modifications: 25% slower, 15% louder.
"""

import sys
from pathlib import Path
from typing import Optional

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import MODELS, VOICE_FILES, RESPONSE_RULES


class VoiceCloner:
    """
    Manages voice cloning and speech synthesis using Coqui XTTS-v2.
    Falls back gracefully if TTS model or voice file is unavailable.
    """

    def __init__(self):
        """Initialize XTTS-v2 model."""
        print("Loading voice cloning model (XTTS-v2)...")

        self.tts = None
        self.tts_loaded = False
        self.speaker_wav = str(VOICE_FILES["periyappa"])

        try:
            import torch
            from TTS.api import TTS

            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"Voice cloning device: {self.device}")

            if not Path(self.speaker_wav).exists():
                raise FileNotFoundError(
                    f"Periyappa's voice file not found at {self.speaker_wav}. "
                    "Please add voices/periyappa.mp3 before generating speech."
                )

            self.tts = TTS(
                model_name=MODELS["tts"],
                progress_bar=False,
                gpu=(self.device == "cuda")
            )
            self.tts_loaded = True
            print("✅ Voice cloning model loaded successfully!")

        except FileNotFoundError as e:
            print(f"⚠️ {e}")
            print("Voice cloning disabled until voice file is added.")
        except Exception as e:
            print(f"⚠️ Could not load XTTS-v2: {e}")
            print("Voice output will be unavailable.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def speak(self, text: str, output_path: str = "output.wav") -> Optional[str]:
        """
        Generate speech in Periyappa's voice for the given text.

        Args:
            text: Tamil text to synthesise
            output_path: File path to save generated WAV audio

        Returns:
            Path to the generated audio file, or None on failure
        """
        if not self.tts_loaded:
            print("⚠️ Voice cloning not available. Returning None.")
            return None

        try:
            self.tts.tts_to_file(
                text=text,
                file_path=output_path,
                speaker_wav=self.speaker_wav,
                language="en",         # English (Reads Tanglish text phonetically)
                split_sentences=True   # Better prosody for long text
            )

            self._apply_voice_characteristics(output_path)
            return output_path

        except Exception as e:
            print(f"❌ Error generating speech: {e}")
            return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _apply_voice_characteristics(self, audio_path: str) -> None:
        """
        Post-process generated audio to reflect Periyappa's style:
        - Slow it down 25% (speaking_speed_multiplier = 0.75)
        - Increase volume 15% (volume_multiplier = 1.15)

        Args:
            audio_path: Path to the WAV file to modify in-place
        """
        try:
            import numpy as np
            import soundfile as sf

            audio, sample_rate = sf.read(audio_path)

            # Time-stretch: make 25% slower
            speed_factor = RESPONSE_RULES["speaking_speed_multiplier"]  # 0.75
            if speed_factor != 1.0:
                stretch_len = int(len(audio) / speed_factor)
                audio = np.interp(
                    np.linspace(0, len(audio) - 1, stretch_len),
                    np.arange(len(audio)),
                    audio if audio.ndim == 1 else audio[:, 0]  # handle mono
                )

            # Volume boost: 15% louder
            volume_factor = RESPONSE_RULES["volume_multiplier"]  # 1.15
            audio = audio * volume_factor

            # Prevent clipping
            audio = np.clip(audio, -1.0, 1.0)

            sf.write(audio_path, audio, sample_rate)

        except Exception as e:
            # Non-fatal: keep original audio if post-processing fails
            print(f"⚠️ Voice post-processing skipped: {e}")

    def is_ready(self) -> bool:
        """Return True if voice cloning is available and voice file exists."""
        return self.tts_loaded and Path(self.speaker_wav).exists()


# Quick test
if __name__ == "__main__":
    cloner = VoiceCloner()
    if cloner.is_ready():
        out = cloner.speak("என்ன மா? எப்படி இருக்க? சாப்டியா?", "test_output.wav")
        print(f"✅ Audio saved: {out}")
    else:
        print("⚠️ Voice cloner not ready. Add voices/periyappa.mp3.")
