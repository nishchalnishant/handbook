"""Lab 01 - Byte-level BPE from scratch.

Key idea: start with the 256 possible bytes as the vocabulary, then repeatedly
merge the most frequent adjacent pair of tokens into a new token.

    pair_count(a, b) = sum over words of  freq(word) * (# of adjacent (a, b) in word)

Working on bytes means *any* string (emoji, Hindi, code, binary bytes) round-trips
exactly: there is no "unknown token", ever.

Pairs with: ../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md
"""
from __future__ import annotations

import re
from collections import Counter

# GPT-2 style pre-tokenization (simplified, no \p classes so stdlib `re` works):
# split into words (with their leading space), numbers, punctuation, whitespace.
# Why: stops merges from crossing word boundaries ("dog." never fuses with " The").
PRETOKENIZE = re.compile(r" ?[^\W\d_]+| ?\d+| ?[^\s\w]+|\s+", re.UNICODE)


def pretokenize(text: str) -> list[str]:
    return PRETOKENIZE.findall(text)


def _merge_word(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    """Replace every non-overlapping occurrence of `pair` in `ids` with `new_id`."""
    out: list[int] = []
    i = 0
    while i < len(ids):
        if i < len(ids) - 1 and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class BPETokenizer:
    """Byte-level BPE. Ids 0..255 are raw bytes; ids >= 256 are learned merges."""

    def __init__(self) -> None:
        self.merges: dict[tuple[int, int], int] = {}  # insertion order = priority
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    # ---- training -------------------------------------------------------
    def train(self, corpus: str, vocab_size: int) -> None:
        """Learn `vocab_size - 256` merges greedily (ties broken by smallest pair, for determinism)."""
        assert vocab_size >= 256
        # Count unique pre-tokens once; train on (word -> frequency). Much faster
        # than re-scanning the raw text each round.
        words = Counter(pretokenize(corpus))
        seqs = {w: list(w.encode("utf-8")) for w in words}
        for new_id in range(256, vocab_size):
            counts: Counter[tuple[int, int]] = Counter()
            for w, ids in seqs.items():
                for pair in zip(ids, ids[1:]):
                    counts[pair] += words[w]
            if not counts:
                break
            best = max(counts, key=lambda p: (counts[p], (-p[0], -p[1])))
            if counts[best] < 2:  # merging a pair seen once only memorizes the corpus
                break
            self.merges[best] = new_id
            self.vocab[new_id] = self.vocab[best[0]] + self.vocab[best[1]]
            seqs = {w: _merge_word(ids, best, new_id) for w, ids in seqs.items()}

    # ---- inference ------------------------------------------------------
    def _encode_word(self, word: str) -> list[int]:
        ids = list(word.encode("utf-8"))
        # Apply merges in the order they were learned: lowest new_id first.
        while len(ids) >= 2:
            candidates = [(self.merges[p], p) for p in zip(ids, ids[1:]) if p in self.merges]
            if not candidates:
                break
            new_id, pair = min(candidates)
            ids = _merge_word(ids, pair, new_id)
        return ids

    def encode(self, text: str) -> list[int]:
        out: list[int] = []
        for w in pretokenize(text):
            out.extend(self._encode_word(w))
        return out

    def decode(self, ids: list[int]) -> str:
        # Concatenate raw bytes first, decode UTF-8 once at the end. A multi-byte
        # character may be split across tokens, so per-token decoding would break.
        return b"".join(self.vocab[i] for i in ids).decode("utf-8", errors="replace")

    def inspect_splits(self, text: str) -> list[str]:
        """Return each token's readable piece representation (useful for spotting subword splits)."""
        return [self.vocab[i].decode("utf-8", errors="replace") for i in self.encode(text)]

    def fertility(self, text: str) -> float:
        """tokens / whitespace-word ratio. Lower is cheaper; unseen scripts/code pay a token tax."""
        n_words = max(1, len(text.split()))
        return len(self.encode(text)) / n_words

    def show_merges(self, n: int = 15) -> list[str]:
        rows = []
        for (a, b), new_id in list(self.merges.items())[:n]:
            rows.append(f"{new_id}: {self.vocab[a]!r} + {self.vocab[b]!r} -> {self.vocab[new_id]!r}")
        return rows


def fertility(tok: BPETokenizer, text: str) -> float:
    """Module-level wrapper for BPETokenizer.fertility(text)."""
    return tok.fertility(text)


ENGLISH = (
    "the quick brown fox jumps over the lazy dog. the dog barks and the fox runs away. "
    "tokenization splits text into tokens and the tokenizer learns common pieces. "
    "the lower the fertility the cheaper the model is to run. "
) * 6
CODE_SAMPLE = (
    "def scaled_dot_product(q, k, v): return torch.softmax((q @ k.T) / d_k**0.5, -1) @ v\n"
    "class GroupedQueryAttention(nn.Module): pass  # kv_cache_bytes = 2 * L * n_kv * hd\n"
) * 2
RARE_WORDS = "antidisestablishmentarianism floccinaucinihilipilification pneumonoultramicroscopicsilicovolcanoconiosis"
HINDI = "मैं भारत में रहता हूँ और मुझे हिंदी भाषा पसंद है। यह एक छोटा वाक्य है। " * 3
GERMAN = "der schnelle braune fuchs springt über den faulen hund und der hund bellt. " * 3


def demo() -> None:
    tok = BPETokenizer()
    # Train mostly on English: the point is to *see* the code, rare-word, and multilingual tax.
    tok.train(ENGLISH + GERMAN[:80], vocab_size=256 + 80)
    print(f"learned {len(tok.merges)} merges; first 12:")
    for row in tok.show_merges(12):
        print("  ", row)

    s = "the fox tokenizes 日本語 and emoji 🦊!"
    ids = tok.encode(s)
    assert tok.decode(ids) == s
    print(f"\nround-trip OK: {s!r} -> {len(ids)} tokens")

    print("\nexample splits (English vs code vs rare word):")
    for label, sample in [
        ("english", "the tokenizer learns common pieces"),
        ("code", "def scaled_dot_product(q, k): return q @ k.T"),
        ("rare", "antidisestablishmentarianism"),
    ]:
        pieces = tok.inspect_splits(sample)
        print(f"  {label:8s} ({len(pieces):2d} toks): {pieces[:14]}")

    print("\nfertility (tokens/word), tokenizer trained on English:")
    for name, text in [
        ("english", ENGLISH),
        ("german", GERMAN),
        ("code", CODE_SAMPLE),
        ("rare", RARE_WORDS),
        ("hindi", HINDI),
    ]:
        print(f"  {name:8s} {tok.fertility(text):5.2f}")


if __name__ == "__main__":
    demo()
