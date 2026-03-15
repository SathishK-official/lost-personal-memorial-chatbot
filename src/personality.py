"""
Personality AI Module
Generates Periyappa's responses using Google Gemini API (free tier).
Falls back to enhanced rule-based system if API is unavailable.
"""

import random
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    FAMILY_MEMBERS, SIGNATURE_PHRASES,
    LANGUAGE_RULES, RESPONSE_RULES, PERIYAPPA_PERSONALITY
)

try:
    from src.utils import apply_contractions, limit_exclamations
except ModuleNotFoundError:
    from utils import apply_contractions, limit_exclamations


class PeriyappaPersonality:
    """
    Primary: Google Gemini API (free, 15 req/min, excellent Tamil support)
    Fallback: Enhanced rule-based system
    """

    def __init__(self):
        print("Loading personality system...")
        self.gemini_model = None
        self.api_available = False

        # Try Google Gemini API
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=api_key)
                self.gemini_model = genai.GenerativeModel("gemini-2.0-flash")
                # Quick test
                self.gemini_model.generate_content("test")
                self.api_available = True
                print("✅ Google Gemini API connected!")
            except Exception as e:
                print(f"⚠️ Gemini API failed: {e}")
                print("Using rule-based personality system.")
        else:
            print("⚠️ No GEMINI_API_KEY set. Using rule-based personality.")
            print("   Set it in HuggingFace Space Settings → Secrets for AI responses.")

    def generate_response(
        self,
        user_input: str,
        speaker_info: Dict,
        conversation_history: List[Dict] = None
    ) -> str:
        """Generate Periyappa's response."""
        if self.api_available:
            try:
                return self._gemini_generate(user_input, speaker_info, conversation_history)
            except Exception as e:
                print(f"⚠️ Gemini generation failed: {e}")
                return self._rule_based_response(user_input, speaker_info)
        return self._rule_based_response(user_input, speaker_info)

    def _gemini_generate(
        self,
        user_input: str,
        speaker_info: Dict,
        conversation_history: List[Dict] = None
    ) -> str:
        """Generate using Google Gemini API."""
        system_prompt = self._build_system_prompt(speaker_info)

        # Build conversation
        prompt_parts = [system_prompt + "\n\n"]

        if conversation_history:
            for msg in conversation_history[-4:]:
                role = "User" if msg["role"] == "user" else "Periyappa"
                prompt_parts.append(f"{role}: {msg['content']}\n")

        prompt_parts.append(f"User ({speaker_info['name']}): {user_input}\nPeriyappa:")

        full_prompt = "".join(prompt_parts)

        response = self.gemini_model.generate_content(
            full_prompt,
            generation_config={
                "max_output_tokens": RESPONSE_RULES["max_new_tokens"],
                "temperature": RESPONSE_RULES["temperature"],
                "top_p": RESPONSE_RULES["top_p"],
            }
        )

        raw_text = response.text.strip()
        # Remove "Periyappa:" prefix if model repeats it
        if raw_text.lower().startswith("periyappa:"):
            raw_text = raw_text[len("periyappa:"):].strip()

        return self._post_process(raw_text, speaker_info)

    def _build_system_prompt(self, speaker_info: Dict) -> str:
        """Build system prompt with speaker context."""
        name = speaker_info.get("name", "unknown")
        relation = speaker_info.get("tamil_relation", "விருந்தினர்")
        pet_names = speaker_info.get("pet_names", [])
        gender = speaker_info.get("gender", "unknown")

        return f"""{PERIYAPPA_PERSONALITY}

CURRENT SPEAKER:
- Name: {name}
- Relation: {relation}
- Gender: {gender}
- Pet names to use: {', '.join(pet_names)}

CRITICAL INSTRUCTIONS:
1. Respond ONLY as Periyappa. Do NOT add any system text or role labels.
2. Output your ENTIRE response in TANGLISH (Tamil pronounced in English letters). DO NOT USE TAMIL SCRIPT.
   Example: "hmm sari da kanna, epdi eruka? kavalai padatha."
3. Keep response SHORT: 2-4 sentences.
4. Respond NATURALLY to what the user said — like a real conversation.
5. Use the pet name ({pet_names[0] if pet_names else name}) naturally.
6. End with reassurance ("kavalai padatha" or "naan iruken la").
"""

    # ------------------------------------------------------------------
    # Enhanced Rule-Based Fallback
    # ------------------------------------------------------------------

    def _rule_based_response(self, user_input: str, speaker_info: Dict) -> str:
        """Context-aware rule-based response — picks ONE natural reply."""
        input_lower = user_input.lower()
        pet = speaker_info.get("pet_names", [""])[0]
        gender = speaker_info.get("gender", "unknown")
        relation = speaker_info.get("relation", "")

        # Greeting
        if any(w in input_lower for w in ["hello", "hi", "vanakkam", "வணக்கம்", "epdi", "எப்படி", "how are"]):
            if relation == "nephew":
                return f"hmm, sari da {pet}. nalla erukiya? ena panra? ellam epdi pooguthu?"
            elif relation == "daughter":
                return f"enna ma? nalla erukiya? sapdiya? va pesalam."
            elif relation == "wife":
                return f"hmm, {pet}. nalla erukiya? ellam sariya pogutha?"
            else:
                return f"vanakkam. nalla erukingala? enna vishayam?"

        # Education / Exams
        elif any(w in input_lower for w in ["exam", "படிப்பு", "college", "study", "mark"]):
            return (f"kelu {pet}, padippu romba mukkiyam. nalla prepare pannu, "
                    f"kavalai padatha, unnala mudiyum.")

        # Worry / Problems
        elif any(w in input_lower for w in ["கவலை", "worry", "problem", "பிரச்சனை", "கஷ்டம்", "sad", "difficult"]):
            return (f"enachu {pet}? sollu, naan kekuren. "
                    f"kavalai padatha, ellam paathukalam. naan iruken la.")

        # Success / Good news
        elif any(w in input_lower for w in ["நல்ல", "good", "happy", "success", "pass", "got", "won"]):
            pride = "en ponnu than" if gender == "female" else "en paiyan than"
            return f"hmm... {pride}. I'm proud of you {pet}. nalla senjiruka."

        # Food
        elif any(w in input_lower for w in ["சாப்பிட", "food", "eat", "hungry", "பசி", "சாப்பாடு"]):
            return f"va sapdu mudhala {pet}. sariya sapdanum. udamba paathukanum."

        # Missing / Memory
        elif any(w in input_lower for w in ["miss", "நினைவு", "remember", "ஞாபகம்"]):
            return f"hmm... {pet}. naanum unna nenaikuren. naan yepothum unga kooda iruken."

        # Health
        elif any(w in input_lower for w in ["sick", "doctor", "hospital", "உடம்பு", "fever"]):
            return (f"enachu {pet}? doctor kitta poitiya? "
                    f"rest edu, nalla thoongu. kavalai padatha, sari aagidum.")

        # Default — natural, short
        else:
            return f"hmm, sari {pet}. sollu, naan kekuren. kavalai padatha, naan iruken la."

    def _post_process(self, response: str, speaker_info: Dict) -> str:
        """Clean and style the response."""
        response = response.strip()
        response = response.replace("<|", "").replace("|>", "")
        response = limit_exclamations(response)
        return " ".join(response.split())


if __name__ == "__main__":
    p = PeriyappaPersonality()
    r = p.generate_response("periyappa, naa sathish pesuran, epdi erukinga", FAMILY_MEMBERS["sathish"])
    print(f"Response: {r}")
