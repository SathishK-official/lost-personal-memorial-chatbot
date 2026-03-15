"""
Speaker Identification Module
Identifies which family member is speaking using SpeechBrain ECAPA-TDNN embeddings.
Compares input audio against pre-computed embeddings for each family member.
"""

import sys
import pickle
from pathlib import Path
from typing import Dict, Tuple, Optional

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import FAMILY_MEMBERS, SPEAKER_CONFIG


class SpeakerIdentifier:
    """
    Identifies speakers by cosine similarity of SpeechBrain ECAPA-TDNN embeddings.
    Uses speechbrain/spkrec-ecapa-voxceleb (free, no auth needed).
    Falls back gracefully if model cannot be loaded.
    """

    def __init__(self):
        """Load the SpeechBrain embedding model and build family embeddings."""
        print("Loading speaker identification model (SpeechBrain ECAPA-TDNN)...")

        self.model = None
        self.model_loaded = False
        self.family_embeddings: Dict = {}

        try:
            from speechbrain.pretrained import EncoderClassifier

            self.model = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir="models/spkrec-ecapa-voxceleb",
                run_opts={"device": "cpu"}
            )

            self.family_embeddings = self._load_or_create_embeddings()
            self.model_loaded = True
            print("✅ Speaker identification ready!")

        except Exception as e:
            print(f"⚠️ Could not load SpeechBrain: {e}")
            print("Speaker auto-identification disabled. Will use default speaker.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def identify(self, audio_path: str) -> Tuple[Optional[str], float]:
        """
        Identify the speaker of an audio file.

        Args:
            audio_path: Path to input audio

        Returns:
            (speaker_name, confidence_score) where speaker_name is None
            if confidence is below the configured threshold.
        """
        if not self.model_loaded or not self.family_embeddings:
            return None, 0.0

        input_embedding = self._create_embedding(audio_path)
        if input_embedding is None:
            return None, 0.0

        import numpy as np
        similarities = {
            name: self._cosine_similarity(input_embedding, emb)
            for name, emb in self.family_embeddings.items()
        }

        best_match = max(similarities, key=similarities.get)
        best_score = float(similarities[best_match])
        threshold = SPEAKER_CONFIG["confidence_threshold"]

        if best_score >= threshold:
            return best_match, best_score
        else:
            return None, best_score

    def is_ready(self) -> bool:
        """Return True if speaker identification is operational."""
        return self.model_loaded and bool(self.family_embeddings)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _create_embedding(self, audio_path: str):
        """
        Generate a voice embedding vector from an audio file.

        Args:
            audio_path: Path to audio file

        Returns:
            Numpy array embedding, or None on error
        """
        try:
            import torch
            import torchaudio
            import numpy as np

            waveform, sample_rate = torchaudio.load(audio_path)

            # Resample to 16 kHz
            if sample_rate != 16000:
                resampler = torchaudio.transforms.Resample(sample_rate, 16000)
                waveform = resampler(waveform)

            # Convert to mono
            if waveform.shape[0] > 1:
                waveform = torch.mean(waveform, dim=0, keepdim=True)

            # SpeechBrain expects (batch, time) shape
            with torch.no_grad():
                embedding = self.model.encode_batch(waveform)

            return embedding.cpu().numpy().squeeze()

        except Exception as e:
            print(f"⚠️ Embedding error for {audio_path}: {e}")
            return None

    def _load_or_create_embeddings(self) -> Dict:
        """
        Load cached embeddings, or create fresh ones for all family members.
        Skips members whose voice files do not exist yet.
        """
        cache_path = SPEAKER_CONFIG["embeddings_cache"]

        if cache_path.exists():
            try:
                with open(cache_path, "rb") as f:
                    embeddings = pickle.load(f)
                print(f"✅ Loaded {len(embeddings)} speaker embeddings from cache.")
                return embeddings
            except Exception as e:
                print(f"⚠️ Cache load failed: {e}")

        print("Building speaker embeddings from voice files...")
        embeddings = {}

        for name, info in FAMILY_MEMBERS.items():
            voice_file = info["voice_file"]
            if not Path(str(voice_file)).exists():
                print(f"  ⚠️ Voice file missing for '{name}': {voice_file}")
                continue

            emb = self._create_embedding(str(voice_file))
            if emb is not None:
                embeddings[name] = emb
                print(f"  ✅ Embedding created for '{name}'")

        # Persist to cache
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_path, "wb") as f:
                pickle.dump(embeddings, f)
            print(f"✅ Saved {len(embeddings)} embeddings to cache.")
        except Exception as e:
            print(f"⚠️ Could not save embedding cache: {e}")

        return embeddings

    @staticmethod
    def _cosine_similarity(emb1, emb2) -> float:
        """
        Compute cosine similarity normalised to [0, 1].

        Args:
            emb1: First embedding numpy array
            emb2: Second embedding numpy array

        Returns:
            Similarity score between 0.0 and 1.0
        """
        import numpy as np
        e1 = emb1 / (np.linalg.norm(emb1) + 1e-8)
        e2 = emb2 / (np.linalg.norm(emb2) + 1e-8)
        raw = float(np.dot(e1, e2))
        # Map [-1, 1] → [0, 1]
        return (raw + 1.0) / 2.0


# Quick test
if __name__ == "__main__":
    sid = SpeakerIdentifier()
    test_audio = "voices/abi.mp3"
    if Path(test_audio).exists() and sid.is_ready():
        name, conf = sid.identify(test_audio)
        print(f"✅ Identified: {name} ({conf:.1%} confidence)")
    else:
        print("⚠️ No test audio or model not ready.")
