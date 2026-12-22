"""
retrieval.py — The Matching Brain of SMART CAMPUS AI

This file loads faq.json and finds the best answer for a student's question.
1. If Sentence Transformers + the local AI model are available, it uses
   AI semantic embeddings (understanding the MEANING of the question).
2. Otherwise, it automatically switches to a simple offline keyword +
   spelling fallback so the chatbot still works without internet.
"""

from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re

# File path for faq.json (always looks in the same folder as this script)
BASE_DIR = Path(__file__).resolve().parent
FAQ_PATH = BASE_DIR / "faq.json"

# Small, fast AI model used for understanding English sentence meaning
MODEL_NAME = "all-MiniLM-L6-v2"

# Common filler words ignored by the offline fallback
STOP_WORDS = {
    "a", "an", "and", "are", "at", "can", "do", "does", "for", "get",
    "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "please",
    "tell", "the", "this", "to", "what", "when", "where", "which", "who",
    "with", "you", "your", "about",
}

# Minimum match score needed before we trust an answer
AI_THRESHOLD = 0.45
FALLBACK_THRESHOLD = 0.35

# Message returned when no FAQ matches reliably
FALLBACK_ANSWER = (
    "I'm sorry, I couldn't find a reliable answer to that question yet. "
    "Try asking about admissions, timings, fees, scholarships, library, "
    "exams, attendance, hostel, transport, placements, or college contact details."
)


def clean_words(text):
    """Turn a sentence into a set of simple lowercase keywords."""
    # Keep only letters and numbers; turn everything else into spaces
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    words = cleaned.split()
    return {word for word in words if word not in STOP_WORDS and len(word) > 1}


def load_faqs(faq_path=FAQ_PATH):
    """Read the list of FAQ dictionaries from faq.json."""
    with open(faq_path, "r", encoding="utf-8") as file:
        return json.load(file)


class CampusRetriever:
    """Finds the most relevant FAQ answer for a student's question."""

    def __init__(self, faq_path=FAQ_PATH):
        self.faqs = load_faqs(faq_path)
        self.model = None
        self.cos_sim = None
        self.faq_embeddings = None
        self.mode = "fallback"  # Changes to "ai" if model loads successfully
        self.status_message = ""

        self._try_load_ai_model()

    def _try_load_ai_model(self):
        """Try to load Sentence Transformers from local storage."""
        allow_download = os.getenv("ALLOW_MODEL_DOWNLOAD", "").lower() in {"1", "true", "yes"}

        try:
            from sentence_transformers import SentenceTransformer, util

            # By default, only load a model that is already saved on this computer.
            # This prevents slow hangs or errors when offline.
            self.model = SentenceTransformer(
                MODEL_NAME,
                local_files_only=not allow_download,
            )
            self.cos_sim = util.cos_sim

            # Combine question + keywords so the AI understands each FAQ clearly
            faq_texts = [
                f"{item['question']} {' '.join(item.get('keywords', []))}"
                for item in self.faqs
            ]
            # Convert every FAQ into a list of numbers (an embedding)
            self.faq_embeddings = self.model.encode(faq_texts, convert_to_tensor=True)
            self.mode = "ai"
            self.status_message = f"AI semantic mode active ({MODEL_NAME})"

        except ImportError:
            self.status_message = (
                "Offline fallback mode active (sentence-transformers is not installed)."
            )
        except Exception:
            self.status_message = (
                f"Offline fallback mode active (local model '{MODEL_NAME}' not found)."
            )

    def find_answer(self, user_question):
        """Return the best matching FAQ result dictionary for user_question."""
        question = (user_question or "").strip()
        if not question:
            return {
                "matched": False,
                "answer": "Please type a college-related question so I can help you!",
                "matched_question": None,
                "category": None,
                "faq_id": None,
                "confidence": 0.0,
                "mode": self.mode,
            }

        if self.mode == "ai":
            best_index, best_score = self._match_with_ai(question)
            threshold = AI_THRESHOLD
        else:
            best_index, best_score = self._match_with_fallback(question)
            threshold = FALLBACK_THRESHOLD

        # Only accept the answer if our confidence score is high enough
        if best_score < threshold:
            return {
                "matched": False,
                "answer": FALLBACK_ANSWER,
                "matched_question": None,
                "category": None,
                "faq_id": None,
                "confidence": round(max(best_score, 0.0), 2),
                "mode": self.mode,
            }

        best_faq = self.faqs[best_index]
        return {
            "matched": True,
            "answer": best_faq["answer"],
            "matched_question": best_faq["question"],
            "category": best_faq.get("category", "General"),
            "faq_id": best_faq.get("id"),
            "confidence": round(float(best_score), 2),
            "mode": self.mode,
        }

    def _match_with_ai(self, question):
        """Use semantic embeddings + cosine similarity to score every FAQ."""
        user_embedding = self.model.encode(question, convert_to_tensor=True)
        scores = self.cos_sim(user_embedding, self.faq_embeddings)[0]
        best_index = int(scores.argmax())
        best_score = float(scores[best_index])
        return best_index, best_score

    def _match_with_fallback(self, question):
        """Simple offline scoring using keywords, word overlap, and spelling similarity."""
        user_words = clean_words(question)
        user_lower = question.lower()

        best_index = 0
        best_score = 0.0

        for index, faq in enumerate(self.faqs):
            faq_question = faq["question"]
            faq_words = clean_words(faq_question)
            faq_keywords = {kw.lower() for kw in faq.get("keywords", [])}
            all_faq_words = faq_words | faq_keywords

            # 1. Exact keyword overlap (gives extra weight to curated keywords)
            keyword_hits = sum(1 for word in user_words if word in all_faq_words)
            keyword_score = keyword_hits / max(len(user_words), 1)

            # 2. Close-spelling match (helps if a student types "libary" or "timngs")
            fuzzy_hits = 0
            for u_word in user_words:
                if any(SequenceMatcher(None, u_word, f_word).ratio() >= 0.8 for f_word in all_faq_words):
                    fuzzy_hits += 1
            fuzzy_score = fuzzy_hits / max(len(user_words), 1)

            # 3. Overall sentence similarity
            sentence_score = SequenceMatcher(None, user_lower, faq_question.lower()).ratio()

            # Combine scores (keyword + fuzzy count most, sentence similarity is a small boost)
            score = (0.5 * keyword_score) + (0.3 * fuzzy_score) + (0.2 * sentence_score)

            if score > best_score:
                best_score = score
                best_index = index

        return best_index, best_score


# Run a quick test when executing: python retrieval.py
if __name__ == "__main__":
    retriever = CampusRetriever()
    print("Mode:", retriever.status_message)
    print("-" * 50)

    sample_questions = [
        "When does the library open?",
        "How can I pay tuition fees?",
        "Do you have Telugu?",
        "What is the recipe for pizza?",
    ]

    for q in sample_questions:
        result = retriever.find_answer(q)
        print(f"Q: {q}")
        print(f"   Matched: {result['matched']} | Score: {result['confidence']} | Mode: {result['mode']}")
        print(f"   A: {result['answer']}\n")
