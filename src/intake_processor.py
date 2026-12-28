"""Text chunking for sponsor meeting notes."""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", (text or "").replace("\r\n", "\n")).strip()


def chunk_notes(
    text: str,
    max_chars: int = 900,
    source_type: str = "current_meeting",
    source_label: str = "Current meeting notes",
    source_weight: float = 1.0,
) -> list[dict]:
    """Split text into paragraph-aware chunks with stable rank ids."""
    normalized = normalize_text(text)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", normalized) if p.strip()]
    chunks: list[dict] = []
    buffer: list[str] = []
    current_len = 0

    metadata = {
        "source_type": source_type,
        "source_label": source_label,
        "source_weight": float(source_weight),
    }

    def flush() -> None:
        nonlocal buffer, current_len
        if buffer:
            text_block = "\n\n".join(buffer).strip()
            chunks.append(
                {
                    "rank": len(chunks) + 1,
                    "text": text_block,
                    "metadata": dict(metadata),
                }
            )
        buffer = []
        current_len = 0

    for paragraph in paragraphs:
        if current_len and current_len + len(paragraph) > max_chars:
            flush()
        buffer.append(paragraph)
        current_len += len(paragraph)
    flush()

    if not chunks and normalized:
        chunks.append(
            {
                "rank": 1,
                "text": normalized[:max_chars],
                "metadata": dict(metadata),
            }
        )
    return chunks


def format_evidence_block(chunks: list[dict]) -> str:
    lines = [
        "RETRIEVED EVIDENCE:",
        "Current meeting notes are authoritative. Previous notes are historical context. Synthetic/anonymized data is directional only.",
        "",
    ]
    for idx, chunk in enumerate(chunks, start=1):
        metadata = chunk.get("metadata", {})
        source_label = metadata.get("source_label", "Unknown source")
        source_weight = metadata.get("source_weight", 1.0)
        score = chunk.get("weighted_score", chunk.get("score"))
        score_text = f" | weighted_score={score:.3f}" if isinstance(score, float) else ""
        lines.append(f"[{idx}] Source: {source_label} | weight={source_weight:.2f}{score_text}")
        lines.append(chunk["text"].strip())
        lines.append("")
    return "\n".join(lines).strip()
