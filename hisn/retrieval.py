from __future__ import annotations

from pathlib import Path
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_RUNBOOKS_DIR = Path(__file__).parent / "data" / "runbooks"
_CACHE: dict | None = None


def _parse_runbook(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    rb_id = path.stem
    title = rb_id
    body = raw

    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, flags=re.DOTALL)
    if match:
        front_matter, body = match.group(1), match.group(2)
        for line in front_matter.splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                key = key.strip().lower()
                val = val.strip().strip('"').strip("'")
                if key == "id":
                    rb_id = val
                elif key == "title":
                    title = val

    body_clean = body.strip()
    snippet_lines = [ln.strip() for ln in body_clean.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    snippet = " ".join(snippet_lines)[:240] or body_clean[:240]

    return {
        "id": rb_id,
        "title": title,
        "body": body_clean,
        "snippet": snippet,
        "search_text": f"{title} {title} {body_clean}",
    }


def _load_index() -> dict:
    global _CACHE
    if _CACHE is not None:
        return _CACHE

    docs = [_parse_runbook(p) for p in sorted(_RUNBOOKS_DIR.glob("*.md"))]
    corpus = [d["search_text"] for d in docs]

    word_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
    char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)

    word_mat = word_vec.fit_transform(corpus) if corpus else None
    char_mat = char_vec.fit_transform(corpus) if corpus else None

    _CACHE = {
        "docs": docs,
        "word_vec": word_vec,
        "char_vec": char_vec,
        "word_mat": word_mat,
        "char_mat": char_mat,
    }
    return _CACHE


def search_runbooks(query: str, k: int = 3) -> list[dict]:
    if not isinstance(query, str) or not query.strip():
        return []

    k_clamped = max(1, min(10, int(k)))
    idx = _load_index()
    docs = idx["docs"]
    if not docs:
        return []

    q_word = idx["word_vec"].transform([query])
    q_char = idx["char_vec"].transform([query])

    word_scores = cosine_similarity(q_word, idx["word_mat"])[0]
    char_scores = cosine_similarity(q_char, idx["char_mat"])[0]
    scores = 0.75 * word_scores + 0.25 * char_scores

    ranked = sorted(
        range(len(docs)),
        key=lambda i: (-float(scores[i]), docs[i]["id"]),
    )

    results = []
    for i in ranked[:k_clamped]:
        d = docs[i]
        results.append(
            {
                "id": d["id"],
                "title": d["title"],
                "snippet": d["snippet"],
                "score": round(float(scores[i]), 6),
            }
        )
    return results