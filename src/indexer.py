"""Step 2 of the pipeline: cut the lecture into chunks and store them.

Each chunk is saved in ChromaDB with its embedding and its page number.
Every lecture gets its own collection, so lectures never mix.
"""

import hashlib
import json
from functools import lru_cache

import chromadb
from chromadb.config import Settings
from chromadb.errors import NotFoundError

import config
from src import llm


@lru_cache(maxsize=1)
def _get_database():
    """Open the ChromaDB folder once and reuse the connection."""
    return chromadb.PersistentClient(
        path=str(config.CHROMA_DIR),
        settings=Settings(anonymized_telemetry=False),
    )


def split_text(text: str) -> list[str]:
    """Split one page into overlapping chunks without cutting words."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + config.CHUNK_SIZE, len(text))
        if end < len(text):
            # Move back to the last space so we do not cut a word in half.
            # We only look in the second half, so chunks never get too small.
            last_space = max(
                text.rfind(" ", start + config.CHUNK_SIZE // 2, end),
                text.rfind("\n", start + config.CHUNK_SIZE // 2, end),
            )
            if last_space != -1:
                end = last_space
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        # Step back a little: the overlap keeps the meaning of a sentence that
        # falls on the border between two chunks.
        start = end - config.CHUNK_OVERLAP
    return chunks


def make_chunks(pages: list[dict]) -> list[dict]:
    """Chunk every page separately, so each chunk has exactly one page number."""
    return [
        {"page": page["page"], "text": chunk}
        for page in pages
        for chunk in split_text(page["text"])
    ]


def collection_name(chunks: list[dict]) -> str:
    """Build a unique name from the chunks and the embedding settings.

    The same lecture always gets the same name, so we can skip work already
    done. Changing the chunk size or the embedding model gives a new name, so
    we never search in old data by mistake.
    """
    content = json.dumps([chunks, config.EMBEDDING_MODEL, config.EMBEDDING_SIZE])
    # A hash is a short "fingerprint" of the content.
    return "lecture_" + hashlib.sha256(content.encode()).hexdigest()[:24]


def index_lecture(pages: list[dict]) -> str:
    """Store the lecture in ChromaDB and return its collection name."""
    database = _get_database()
    chunks = make_chunks(pages)
    name = collection_name(chunks)

    # If this lecture is already fully stored, there is nothing to do.
    try:
        if database.get_collection(name, embedding_function=None).count() == len(
            chunks
        ):
            return name
    except NotFoundError:
        pass  # First time we see this lecture.

    # Embed first. If Gemini fails here, no half-finished collection is left.
    vectors = llm.embed_documents([chunk["text"] for chunk in chunks])

    # "get_or_create" and "upsert" (add or replace) are safe even when two
    # visitors upload the same lecture at the same moment.
    collection = database.get_or_create_collection(
        name,
        embedding_function=None,  # We create the embeddings ourselves.
        metadata={"hnsw:space": "cosine"},  # Compare vectors by cosine distance.
    )
    collection.upsert(
        ids=[str(number) for number in range(len(chunks))],
        embeddings=vectors,
        documents=[chunk["text"] for chunk in chunks],
        metadatas=[{"page": chunk["page"]} for chunk in chunks],
    )
    return name


def search(name: str, question: str, top_k: int = config.TOP_K) -> list[dict]:
    """Return the chunks closest in meaning to the question, best first."""
    collection = _get_database().get_collection(name, embedding_function=None)
    result = collection.query(
        query_embeddings=[llm.embed_query(question)],
        n_results=min(top_k, collection.count()),
    )
    # ChromaDB returns one list per question. We asked one, so we take item [0].
    return [
        {"page": metadata["page"], "text": text, "distance": distance}
        for text, metadata, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]
