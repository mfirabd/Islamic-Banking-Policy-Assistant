"""Step 1: turn PDFs into small pieces of text that remember their source page."""

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class Chunk:
    id: str
    text: str
    source: str  # file name
    page: int    # PDF page, starting from 1


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into pieces of at most `size` characters, without cutting words."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be 0 or more, and smaller than size")

    text = " ".join(text.split())  # PDF text is full of stray line breaks
    pieces = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start, end)
            if space > start + overlap:
                end = space
        pieces.append(text[start:end].strip())
        if end == len(text):
            break

        # Step back by `overlap`, then forward to the start of the next word.
        start = end - overlap
        space = text.find(" ", start, end)
        if space != -1:
            start = space + 1
    return pieces


def load_pdf(path: Path, size: int, overlap: int) -> list[Chunk]:
    """Chunk each page separately, so every chunk has one exact page to cite."""
    chunks = []
    for page_number, page in enumerate(PdfReader(path).pages, start=1):
        pieces = split_text(page.extract_text() or "", size, overlap)
        for i, piece in enumerate(pieces):
            chunks.append(
                Chunk(
                    id=f"{path.stem}-p{page_number}-{i}",
                    text=piece,
                    source=path.name,
                    page=page_number,
                )
            )
    return chunks
