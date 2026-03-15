"""
Main Gradio Application — Periyappa Memorial AI
Single-page voice memorial interface with manual person selection.
Designed for Hugging Face Spaces (free tier, CPU/GPU).
"""

# ── Accept Coqui TOS automatically (avoids interactive prompt blocking startup)
import os
os.environ["COQUI_TOS_AGREED"] = "1"

# ── Monkey-patch gradio_client to fix json_schema_to_python_type crash ──────
import gradio_client.utils as _gc_utils
_original_json_schema_fn = _gc_utils._json_schema_to_python_type
def _patched_json_schema_to_python_type(schema, defs):
    if isinstance(schema, bool):
        return "Any"
    return _original_json_schema_fn(schema, defs)
_gc_utils._json_schema_to_python_type = _patched_json_schema_to_python_type

import gradio as gr
import tempfile
import time
from pathlib import Path
from typing import Optional, Tuple, List

# ── Project root on sys.path ────────────────────────────────────────────────
import sys
sys.path.insert(0, str(Path(__file__).parent))

from config import FAMILY_MEMBERS, UI_CONFIG, VOICE_FILES, MEMORY_CONFIG

try:
    from src.personality import PeriyappaPersonality
    from src.voice_cloning import VoiceCloner
    from src.speech_recognition import SpeechRecognizer
    from src.memory_system import MemorySystem
    from src.utils import format_conversation_history, get_speaker_display_name, format_timestamp
except ImportError:
    from personality import PeriyappaPersonality
    from voice_cloning import VoiceCloner
    from speech_recognition import SpeechRecognizer
    from memory_system import MemorySystem
    from utils import format_conversation_history, get_speaker_display_name, format_timestamp

# ══════════════════════════════════════════════════════════════════════════════
# INITIALISE ALL COMPONENTS
# ══════════════════════════════════════════════════════════════════════════════
print("=" * 60)
print("🙏  PERIYAPPA MEMORIAL AI — INITIALISING")
print("=" * 60)

personality       = PeriyappaPersonality()
voice_cloner      = VoiceCloner()
speech_recognizer = SpeechRecognizer()
memory_system     = MemorySystem()

# Track session start time
SESSION_START = time.time()

print("\n✅  All systems initialised!\n")


# ── Person selection mapping ─────────────────────────────────────────────────
PERSON_CHOICES = {
    "Sathish (மருமகன்)": "sathish",
    "Abi (மகள்)": "abi",
    "Rani (மனைவி)": "rani",
    "Chitra (நாத்தனார்)": "chitra",
    "Others (மற்றவர்கள்)": None,
}


# ══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def _save_audio_from_gradio(audio_input):
    """
    Save Gradio microphone audio to a temp WAV file.
    Handles multiple input formats:
      - (sample_rate, numpy_array) tuple
      - filepath string
      - None
    Returns (file_path, error_message) tuple.
    """
    import numpy as np

    if audio_input is None:
        return None, "No audio input received. Please record first."

    # Case 1: Already a file path string
    if isinstance(audio_input, str):
        if os.path.exists(audio_input):
            return audio_input, None
        return None, f"Audio file not found: {audio_input}"

    # Case 2: Tuple (sample_rate, numpy_array)
    try:
        sample_rate, data = audio_input
        print(f"🎤 Audio received: sr={sample_rate}, shape={data.shape}, dtype={data.dtype}")

        # Ensure numpy array
        data = np.array(data)

        # Handle empty audio
        if data.size == 0:
            return None, "Audio is empty. Please record a longer message."

        # Convert int16 to float32 (Gradio sometimes sends int16)
        if data.dtype == np.int16:
            data = data.astype(np.float32) / 32768.0
        elif data.dtype == np.int32:
            data = data.astype(np.float32) / 2147483648.0

        # Ensure correct shape for soundfile: (samples,) or (samples, channels)
        if data.ndim > 2:
            data = data.squeeze()
        if data.ndim == 2 and data.shape[0] < data.shape[1]:
            data = data.T  # (channels, samples) → (samples, channels)

        import soundfile as sf
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        sf.write(tmp.name, data, sample_rate)
        print(f"✅ Audio saved to {tmp.name}")
        return tmp.name, None

    except Exception as e:
        error_msg = f"Could not process audio: {type(e).__name__}: {e}"
        print(f"⚠️ {error_msg}")
        return None, error_msg


def _get_session_info(msg_count: int) -> str:
    """Build the session info string for the footer."""
    elapsed = int(time.time() - SESSION_START)
    mins = elapsed // 60
    secs = elapsed % 60
    return (
        f"🎁 A memorial gift for our family | குடும்பத்திற்கான நினைவு பரிசு\n"
        f"⏱️ Session: {mins}m {secs}s  •  💬 Messages: {msg_count}"
    )


# ══════════════════════════════════════════════════════════════════════════════
# MAIN CONVERSATION HANDLER
# ══════════════════════════════════════════════════════════════════════════════

def handle_conversation(
    audio,
    person_choice: str,
    state_history: List,
    state_msg_count: int
) -> Tuple[str, str, Optional[str], str, List, int]:
    """
    Main handler: record → transcribe → respond as Periyappa → voice.

    Args:
        audio: Gradio audio tuple (sample_rate, np_array)
        person_choice: Selected person from radio buttons
        state_history: Conversation history
        state_msg_count: Message counter

    Returns:
        speaker_label, response_text, audio_path,
        session_info, updated_history, updated_msg_count
    """

    # ── Step 0: Validate audio ───────────────────────────────────────────
    audio_path, audio_error = _save_audio_from_gradio(audio)
    if not audio_path:
        return (
            f"❌ {audio_error}",
            "",
            None,
            _get_session_info(state_msg_count),
            state_history,
            state_msg_count
        )

    # ── Step 1: Resolve speaker from selection ───────────────────────────
    speaker_key = PERSON_CHOICES.get(person_choice)

    if speaker_key and speaker_key in FAMILY_MEMBERS:
        info = FAMILY_MEMBERS[speaker_key]
        speaker_label = f"👤 {info['name']} ({info['tamil_relation']}) பேசுகிறார்"
    else:
        # "Others" — neutral speaker
        speaker_key = None
        speaker_label = "👤 விருந்தினர் பேசுகிறார் | Guest speaking"

    # ── Step 2: Transcribe speech ────────────────────────────────────────
    result = speech_recognizer.transcribe(audio_path, language="ta")
    user_text = result.get("text", "").strip()

    if not user_text:
        return (
            speaker_label,
            "⚠️ குரலை புரிந்து கொள்ள முடியவில்லை. மீண்டும் பேசுங்கள்.\n"
            "Could not understand. Please speak clearly and try again.",
            None,
            _get_session_info(state_msg_count),
            state_history,
            state_msg_count
        )

    # ── Step 3: Build speaker info ───────────────────────────────────────
    if speaker_key:
        speaker_info = FAMILY_MEMBERS[speaker_key]
    else:
        # "Others" — generic guest info
        speaker_info = {
            "name": "Guest",
            "tamil_name": "விருந்தினர்",
            "relation": "guest",
            "tamil_relation": "விருந்தினர்",
            "age": 30,
            "gender": "unknown",
            "pet_names": ["நண்பா"],
            "tone": "respectful_warm",
            "topics": ["general"],
            "voice_file": None,
            "example_greetings": [
                "வணக்கம், எப்படி இருக்கீங்க?",
            ]
        }

    # ── Step 4: Memory check ─────────────────────────────────────────────
    augmented_input = user_text
    mem_speaker = speaker_key or "guest"
    if memory_system.should_recall_memory(user_text):
        mems = memory_system.recall_memories(user_text, mem_speaker, n_results=2)
        if mems:
            extra = " ".join(m["text"] for m in mems)
            augmented_input = f"{user_text}\n[Context: {extra}]"

    # ── Step 5: Generate Periyappa's response ────────────────────────────
    llm_history = format_conversation_history(state_history[-6:])
    response_text = personality.generate_response(augmented_input, speaker_info, llm_history)

    # Memory store
    memory_note = ""
    if memory_system.should_store_memory(user_text):
        memory_system.store_memory(mem_speaker, f"User said: {user_text}", {"topic": "general"})
        memory_note = "\n\n💾 நினைவில் சேமிக்கப்பட்டது"

    display_response = f"🗣️ You said: {user_text}\n\n💬 Periyappa: {response_text}{memory_note}"

    # ── Step 6: Generate voice response ──────────────────────────────────
    audio_out = f"output_{format_timestamp()}.wav"
    audio_result = voice_cloner.speak(response_text, audio_out)

    # ── Step 7: Update state ─────────────────────────────────────────────
    new_count = state_msg_count + 1
    new_history = state_history + [(user_text, response_text)]

    return (
        speaker_label,
        display_response,
        audio_result,
        _get_session_info(new_count),
        new_history,
        new_count
    )


# ══════════════════════════════════════════════════════════════════════════════
# CUSTOM CSS — Warm memorial aesthetic
# ══════════════════════════════════════════════════════════════════════════════
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Tamil:wght@300;400;600;700&family=Inter:wght@300;400;600&display=swap');

:root {
    --gold: #d4a04a;
    --gold-light: #f8d49a;
    --dark-bg: #0f1923;
    --dark-card: #1a2a3a;
    --warm-bg: #faf6f0;
    --text-light: #e8e0d4;
    --accent-green: #4ade80;
}

* { font-family: 'Noto Sans Tamil', 'Inter', sans-serif !important; }

.gradio-container {
    max-width: 600px !important;
    margin: 0 auto !important;
    padding: 0 !important;
    background: var(--dark-bg) !important;
}

/* ── Avatar Section ────────────────────────────────────────────────── */
.avatar-section {
    text-align: center;
    padding: 32px 16px 20px;
    background: linear-gradient(180deg, #0a1628 0%, #152238 60%, #1a2a3a 100%);
}

.avatar-section img {
    width: 140px;
    height: 140px;
    border-radius: 50%;
    border: 3px solid var(--gold);
    box-shadow: 0 0 30px rgba(212, 160, 74, 0.3);
    object-fit: cover;
}

.avatar-name {
    color: var(--gold-light);
    font-size: 24px;
    font-weight: 700;
    margin: 14px 0 4px;
    letter-spacing: 0.5px;
}

.avatar-subtitle {
    color: #8a9bb5;
    font-size: 14px;
    margin: 0;
    font-weight: 300;
}

.avatar-divider {
    width: 60px;
    height: 2px;
    background: var(--gold);
    margin: 16px auto 0;
    border-radius: 1px;
}

/* ── Person Selector ─────────────────────────────────────────────── */
.person-selector {
    padding: 4px 0 !important;
}

.person-selector .wrap {
    gap: 8px !important;
    justify-content: center !important;
}

.person-selector label span {
    font-size: 14px !important;
    font-weight: 600 !important;
    padding: 8px 16px !important;
    border-radius: 20px !important;
    border: 1.5px solid rgba(212, 160, 74, 0.3) !important;
    background: rgba(26, 42, 58, 0.6) !important;
    color: var(--text-light) !important;
    transition: all 0.2s ease !important;
}

.person-selector label input:checked + span {
    background: var(--gold) !important;
    color: #0f1923 !important;
    border-color: var(--gold) !important;
    box-shadow: 0 2px 12px rgba(212, 160, 74, 0.4) !important;
}

/* ── Speaker Label ───────────────────────────────────────────────── */
.speaker-badge textarea {
    text-align: center !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    background: rgba(74, 222, 128, 0.08) !important;
    border: 1.5px solid rgba(74, 222, 128, 0.3) !important;
    border-radius: 12px !important;
    color: var(--accent-green) !important;
    min-height: 32px !important;
    padding: 6px !important;
}

/* ── Response Box ─────────────────────────────────────────────────── */
.response-display textarea {
    font-size: 16px !important;
    line-height: 1.8 !important;
    background: var(--warm-bg) !important;
    border: 2px solid var(--gold) !important;
    border-radius: 16px !important;
    color: #1a1a2e !important;
    padding: 16px !important;
    min-height: 100px !important;
}

/* ── Audio Components ─────────────────────────────────────────────── */
audio {
    width: 100% !important;
    border-radius: 12px !important;
    margin-top: 4px;
}

/* ── Main Talk Button ─────────────────────────────────────────────── */
button.primary {
    min-height: 60px !important;
    font-size: 18px !important;
    font-weight: 700 !important;
    border-radius: 16px !important;
    background: linear-gradient(135deg, var(--gold) 0%, #c48a30 100%) !important;
    color: #0f1923 !important;
    letter-spacing: 0.5px !important;
    box-shadow: 0 4px 20px rgba(212, 160, 74, 0.3) !important;
    transition: all 0.2s ease !important;
    border: none !important;
}

button.primary:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 28px rgba(212, 160, 74, 0.5) !important;
}

button { min-height: 44px !important; }

/* ── Session Footer ───────────────────────────────────────────────── */
.session-footer textarea {
    text-align: center !important;
    font-size: 12px !important;
    background: transparent !important;
    border: none !important;
    color: #6b7f99 !important;
    line-height: 1.6 !important;
    min-height: 40px !important;
}

/* ── Gift Banner ──────────────────────────────────────────────────── */
.gift-banner {
    text-align: center;
    padding: 12px;
    border-top: 1px solid rgba(212, 160, 74, 0.15);
    margin-top: 8px;
}

.gift-banner p {
    color: #6b7f99;
    font-size: 11px;
    margin: 2px 0;
}

.gift-banner .heart {
    color: #e74c3c;
}

/* ── Mic input styling ────────────────────────────────────────────── */
.mic-input .wrap {
    border: 2px dashed rgba(212, 160, 74, 0.3) !important;
    border-radius: 16px !important;
    background: rgba(26, 42, 58, 0.5) !important;
}
"""


# ══════════════════════════════════════════════════════════════════════════════
# GRADIO INTERFACE — Single Page Voice Memorial
# ══════════════════════════════════════════════════════════════════════════════

# Check if avatar exists
avatar_path = Path(__file__).parent / "periyappa_avatar.png"
avatar_exists = avatar_path.exists()

with gr.Blocks(
    title="Periyappa Memorial AI | பெரியப்பா நினைவு AI",
    theme=gr.themes.Soft(),
    css=CUSTOM_CSS
) as demo:

    # ── Shared state ─────────────────────────────────────────────────────
    state_history   = gr.State([])
    state_msg_count = gr.State(0)

    # ── Avatar + Name Header ─────────────────────────────────────────────
    if avatar_exists:
        gr.HTML(f"""
            <div class="avatar-section">
                <img src="file/periyappa_avatar.png" alt="Periyappa Mohan" />
                <div class="avatar-name">R. MOHAN</div>
                <p class="avatar-subtitle">பெரியப்பா மோகன் நினைவாக</p>
                <div class="avatar-divider"></div>
            </div>
        """)
    else:
        gr.HTML("""
            <div class="avatar-section">
                <div style="font-size:80px; margin-bottom:8px;">🙏</div>
                <div class="avatar-name">R. MOHAN</div>
                <p class="avatar-subtitle">பெரியப்பா மோகன் நினைவாக</p>
                <div class="avatar-divider"></div>
            </div>
        """)

    # ── Person Selector ──────────────────────────────────────────────────
    gr.HTML('<div style="text-align:center; color:#8a9bb5; font-size:13px; margin:8px 0 2px;">யார் பேசுகிறீர்கள்? | Who is speaking?</div>')

    person_selector = gr.Radio(
        choices=list(PERSON_CHOICES.keys()),
        value="Sathish (மருமகன்)",
        label="",
        show_label=False,
        elem_classes=["person-selector"]
    )

    # ── Speaker Label ────────────────────────────────────────────────────
    speaker_label = gr.Textbox(
        value="👤 Sathish (மருமகன்) பேசுகிறார்",
        label="",
        interactive=False,
        lines=1,
        elem_classes=["speaker-badge"],
        show_label=False
    )

    # ── Periyappa's Response ─────────────────────────────────────────────
    response_display = gr.Textbox(
        label="💬 Periyappa says | பெரியப்பா சொல்கிறார்",
        value="",
        interactive=False,
        lines=6,
        elem_classes=["response-display"],
        placeholder="Record your voice and tap 'Talk to Periyappa' to hear his response..."
    )

    # ── Voice Response Player ────────────────────────────────────────────
    response_audio = gr.Audio(
        label="🔊 Periyappa's Voice | பெரியப்பா குரல்",
        type="filepath",
        interactive=False
    )

    # ── Microphone Input ─────────────────────────────────────────────────
    gr.HTML('<div style="height:8px"></div>')

    audio_input = gr.Audio(
        label="🎤 Record your voice | குரலை பதிவு செய்யுங்கள்",
        type="numpy",
        sources=["microphone"],
        elem_classes=["mic-input"]
    )

    # ── Main Action Button ───────────────────────────────────────────────
    talk_btn = gr.Button(
        "🗣️ Talk to Periyappa | பெரியப்பாவிடம் பேசு",
        variant="primary",
        size="lg"
    )

    # ── Session Info Footer ──────────────────────────────────────────────
    session_info = gr.Textbox(
        value=_get_session_info(0),
        label="",
        interactive=False,
        lines=2,
        elem_classes=["session-footer"],
        show_label=False
    )

    gr.HTML("""
        <div class="gift-banner">
            <p>Made with <span class="heart">❤️</span> as a memorial gift</p>
            <p>நினைவாக உருவாக்கப்பட்டது</p>
        </div>
    """)

    # ── Update speaker label when person changes ─────────────────────────
    def update_speaker_label(choice):
        key = PERSON_CHOICES.get(choice)
        if key and key in FAMILY_MEMBERS:
            info = FAMILY_MEMBERS[key]
            return f"👤 {info['name']} ({info['tamil_relation']}) பேசுகிறார்"
        return "👤 விருந்தினர் பேசுகிறார் | Guest speaking"

    person_selector.change(
        fn=update_speaker_label,
        inputs=[person_selector],
        outputs=[speaker_label]
    )

    # ── Wire the main button ─────────────────────────────────────────────
    talk_btn.click(
        fn=handle_conversation,
        inputs=[audio_input, person_selector, state_history, state_msg_count],
        outputs=[
            speaker_label,
            response_display,
            response_audio,
            session_info,
            state_history,
            state_msg_count
        ]
    )


# ══════════════════════════════════════════════════════════════════════════════
# LAUNCH
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        show_error=True,
        allowed_paths=[str(Path(__file__).parent)]
    )
