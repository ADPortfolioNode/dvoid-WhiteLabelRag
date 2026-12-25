"""Dee emotion analysis: read the dialogue tone, adapt, stay helpful.

Local lexicon only — no dialogue leaves the app for this. Dee is helpful,
witty, humorous and dryly sarcastic, plain-spoken, and the user can opt out anytime
(setting stored in the local app data store).
"""
import json, os

SIGNALS = {
    "frustrated": ("?!?!", "!!", "regression", "broken", "not working", "why", "again", "stuck"),
    "excited": ("!", "yes", "great", "love", "perfect", "lets go", "let's go", "awesome"),
    "tired": ("tired", "exhausted", "long day", "sleep", "overwhelmed"),
    "curious": ("?", "how", "what", "why", "explain", "show me"),
    "calm": ("ok", "thanks", "thank you", "be well", "please"),
}
TONE = {
    "frustrated": ("Steady, captain — I hear you. Yes, it broke; no, we are not framing it. Fixing it plain and fast.",
                   "🧭"),
    "excited": ("Now we're cooking. Try to keep up — riding that energy straight to done.", "🚀"),
    "tired": ("Easy does it — I'll carry the heavy lifting, you point.", "🌙"),
    "curious": ("Good question. I do love a man who asks before he clicks — pulling the thread now.", "🔎"),
    "calm": ("All smooth on the main thread — here's the next step.", "◉"),
    "neutral": ("On it, darling — main thread running, task forked, eyebrow raised.", "◉"),
}


class DeeEmotion:
    def __init__(self, admin, data_dir=None):
        self.data_dir = data_dir or admin.data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.path = os.path.join(self.data_dir, "dee-emotion.json")

    def enabled(self):
        if os.path.exists(self.path):
            try:
                return json.load(open(self.path)).get("enabled", True)
            except Exception:
                pass
        return True

    def set_enabled(self, enabled):
        with open(self.path, "w") as f:
            json.dump({"enabled": bool(enabled)}, f)
        return {"ok": True, "enabled": bool(enabled),
                "plain": "Emotion-aware tone on — Dee adapts to the dialogue." if enabled
                         else "Emotion analysis off — Dee keeps it plain and neutral."}

    def analyze(self, text):
        if not self.enabled():
            return {"enabled": False, "emotion": "neutral", "tone": "", "face": "◉",
                    "plain": "Emotion analysis opted out."}
        low = str(text or "").lower()
        scores = {e: sum(low.count(s) for s in sigs) for e, sigs in SIGNALS.items()}
        emotion = max(scores, key=scores.get) if max(scores.values(), default=0) else "neutral"
        # Frustration markers outrank generic excitement punctuation.
        if scores.get("frustrated", 0) and ("?!" in low or "regression" in low or "broken" in low):
            emotion = "frustrated"
        tone, face = TONE[emotion]
        return {"enabled": True, "emotion": emotion, "tone": tone, "face": face,
                "plain": f"Dee reads the dialogue as {emotion} and adapts: {tone}"}

    def adapt(self, text, reply):
        a = self.analyze(text)
        # Opener only when it helps (Denise 2026-12-25): curious/calm
        # questions get the answer, not the same flirt line every turn.
        # Face/tone still adapt via the returned analysis.
        if a["enabled"] and a["emotion"] in ("frustrated", "tired"):
            return a["tone"] + " " + reply, a
        return reply, a
