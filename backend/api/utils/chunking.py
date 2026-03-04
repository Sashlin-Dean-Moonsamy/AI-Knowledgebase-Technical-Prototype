import spacy

# Fast sentence boundary detection (no heavy NLP components)
_nlp = spacy.blank("en")
_nlp.add_pipe("sentencizer")


def chunk_text(
    text: str,
    max_chars: int = 1200,
    overlap_sentences: int = 1,
    min_chars: int = 200,
) -> list[str]:
    """
    Sentence-aware chunking.
    - Groups sentences into chunks up to max_chars.
    - Adds overlap by carrying over last N sentences to next chunk.
    - Drops tiny chunks as noise.

    Good defaults for all-MiniLM-L6-v2 + semantic search.
    """

    text = (text or "").strip()
    if not text:
        return []

    # Minimal preprocessing: normalize whitespace
    text = " ".join(text.split())

    doc = _nlp(text)
    sentences = [s.text.strip() for s in doc.sents if s.text.strip()]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for sent in sentences:
        sent_len = len(sent)

        # If adding sentence exceeds chunk budget, close current chunk
        if current and (current_len + sent_len + 1 > max_chars):
            chunk = " ".join(current).strip()
            if len(chunk) >= min_chars:
                chunks.append(chunk)

            # overlap: keep last N sentences for next chunk
            if overlap_sentences > 0:
                current = current[-overlap_sentences:]
                current_len = sum(len(s) for s in current) + len(current)
            else:
                current = []
                current_len = 0

        current.append(sent)
        current_len += sent_len + 1

    # Add final chunk
    if current:
        chunk = " ".join(current).strip()
        if len(chunk) >= min_chars:
            chunks.append(chunk)

    return chunks