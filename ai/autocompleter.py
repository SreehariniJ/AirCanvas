"""Word autocomplete engine for recognised text."""

from typing import List
from core.logger import get_logger

log = get_logger("autocomplete")

# Basic vocabulary (extensible)
_VOCAB = sorted({
    "hello", "help", "here", "her", "heat", "head", "heap", "hear", "heart",
    "the", "there", "their", "them", "then", "they",
    "world", "word", "work", "worth", "more",
    "and", "are", "any", "all", "also",
    "for", "from", "find", "first",
    "with", "will", "when", "what", "where",
    "can", "could", "come",
    "have", "has", "had",
    "this", "that", "than",
    "not", "now", "new", "next", "number",
    "one", "only", "other", "our", "out",
    "about", "after", "again",
    "back", "been", "before", "between",
    "do", "did", "down",
    "each", "even", "end",
    "good", "great", "get",
    "just",
    "know",
    "like", "long", "look",
    "make", "many", "may", "most", "much", "my",
    "people", "part", "place",
    "right",
    "same", "say", "see", "she", "should", "show", "small", "so", "some", "still",
    "take", "tell", "think", "time", "to", "too", "two",
    "up", "us", "use",
    "very",
    "want", "way", "we", "well", "were",
    "year", "you", "your",
})


class AutoCompleter:
    """Prefix-based word suggestions from a fixed vocabulary."""

    def __init__(self, vocab: List[str] | None = None) -> None:
        self._vocab = vocab or list(_VOCAB)

    def suggest(self, prefix: str, limit: int = 5) -> List[str]:
        """Return up to *limit* words starting with *prefix*."""
        if not prefix or len(prefix) < 1:
            return []
        low = prefix.lower()
        return [w for w in self._vocab if w.startswith(low)][:limit]
