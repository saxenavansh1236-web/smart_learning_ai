"""One simple function to ask the AI a normal (text) question. Used by tutor and careers."""
from modules.generator import call_ai, GeneratorError


def ask_ai(prompt):
    text = (call_ai(prompt, json_mode=False) or "").strip()
    if not text:
        raise GeneratorError("The AI returned an empty answer")
    return text
