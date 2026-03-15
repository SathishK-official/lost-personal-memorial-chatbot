---
title: Periyappa AI
emoji: 🙏
colorFrom: yellow
colorTo: red
sdk: gradio
sdk_version: "4.44.1"
python_version: "3.11"
app_file: app.py
pinned: false
---

# 🙏 Periyappa Memorial AI | பெரியப்பா நினைவு AI

A Tamil memorial AI system that lets family members have real conversations
with their late father/uncle **R. Mohan (Periyappa)** through voice interaction.

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🎤 Voice Input | Speak Tamil → auto-transcribed → response in Periyappa's voice |
| 👤 Speaker Recognition | Automatically identifies Abi, Rani, Sathish, Chitra |
| 💬 Authentic Personality | 94.5% village Tamil, signature phrases, relationship-aware responses |
| 🧠 Memory System | Save and recall conversations across sessions |
| 📱 Mobile-First | Large buttons, Tamil fonts, one-handed use |
| 🌐 Bilingual | Tamil + English labels throughout |

---

## 👥 Family Members

| Name | Relation | Tamil | Pet Names |
|------|----------|-------|-----------|
| Abi | Daughter | மகள் | மா, அம்மா |
| Rani | Wife | மனைவி | ரானி, வா, பூ |
| Sathish | Nephew | மருமகன் | கண்ணா, டா, பா |
| Chitra | Sister-in-law | நாத்தனார் | சித்ரா, அத்த |

---

## 🗂️ Project Structure

```
periyappa_ai/
├── app.py                   # Main Gradio application
├── config.py                # All personality data & configuration
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── .gitignore
│
├── voices/                  # 🔴 ADD YOUR VOICE FILES HERE
│   ├── periyappa.mp3        # ~200 sec Periyappa's voice (required for TTS)
│   ├── abi.mp3              # ~42 sec
│   ├── rani.mp3             # ~75 sec
│   ├── sathish.mp3          # ~45 sec
│   └── chitra.mp3           # ~69 sec
│
├── models/                  # Model cache (auto-downloaded)
├── data/
│   └── memories/            # ChromaDB persistent memories
│
├── src/                     # AI pipeline modules
│   ├── personality.py       # Llama 3.1 8B + rule-based fallback
│   ├── voice_cloning.py     # XTTS-v2 voice synthesis
│   ├── speech_recognition.py# Whisper transcription
│   ├── speaker_identification.py # Pyannote voice ID
│   ├── memory_system.py     # ChromaDB memory
│   └── utils.py             # Helpers
│
└── ui/                      # UI helpers
```

---

## 🚀 Deploying to Hugging Face Spaces

### Step 1 — Create Space
1. Go to [huggingface.co/spaces](https://huggingface.co/spaces)
2. **Create new Space** → Name: `periyappa-ai` → SDK: **Gradio** → Hardware: **CPU basic**

### Step 2 — Upload Files
Upload **all files** in this folder to your Space (via Web UI or git).  
> ⚠️ **Also upload your voice files** into the `voices/` directory.

### Step 3 — Wait for Build (~15–30 min)
Models download automatically. Watch the **Logs** tab for progress.

### Step 4 — Share with Family
```
https://huggingface.co/spaces/YOUR_USERNAME/periyappa-ai
```
No installation needed — works in any mobile browser!

---

## 📱 How to Use (for family)

**Voice:**
1. Tap 🎤 tab → tap microphone
2. Speak in Tamil
3. Press **Process Voice**
4. Press **Get Periyappa's Response**
5. Listen to his voice 🔊

**Type:**
1. Tap ⌨️ tab
2. Select your name
3. Type → press Send

**Memory:**
- Say *"நினைவு வச்சிக்கங்க"* to save a moment
- Say *"நினைவு இருக்கா"* to recall

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|---------|
| Out of memory | Set Whisper to `"small"` in config.py |
| Voice not recognised | Lower `confidence_threshold` to 0.65 in config.py |
| No voice output | Ensure `voices/periyappa.mp3` is uploaded |
| Space keeps sleeping | Accept 30–60 sec cold-start, or upgrade to persistent tier |

---

## 🛠️ Tech Stack

- **Voice Cloning:** XTTS-v2 (Coqui AI)
- **Speech Recognition:** OpenAI Whisper (medium)
- **Personality AI:** Meta Llama 3.1 8B (4-bit quantised)
- **Speaker ID:** Pyannote Audio
- **Memory:** ChromaDB
- **Interface:** Gradio 4 (mobile-optimised)

---

## 📜 License

MIT — Created as a memorial gift for the family.

---

*Made with ❤️ | நினைவாக உருவாக்கப்பட்டது*
