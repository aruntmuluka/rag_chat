import os

from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pinecone import Pinecone, ServerlessSpec
from pypdf import PdfReader

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]

print(PROJECT_ROOT)
docs_dir = PROJECT_ROOT / "sample_docs"

embedding_model = "text-embedding-3-small"
embeddings_dims = 1536

index_name = "raun-chat"

client = OpenAI()

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])


def get_index():
    # if index_name not in pc.list_indexes().names():
    #     pc.create_index(
    #         name=index_name,
    #         dimension=embeddings_dims,
    #         metric="cosine",
    #         spec=ServerlessSpec(cloud="aws", region="us-east-1")
    #     )
    return pc.Index(index_name)

def load_pages(path: Path):
    for i, page in enumerate(PdfReader(path).pages, start=1):
        yield i, page.extract_text() or ""

def chunk(text: str, size: int = 1000, overlap: int = 200):
    text = " ".join(text.split())
    start = 0
    while start < len(text):
        yield text[start : start + size]
        start += size - overlap
        
def embed(texts: list[str]) -> list[list[float]]:
    res = client.embeddings.create(model=embedding_model, input=texts)
    return [d.embedding for d in res.data]

def ingest(folder: Path = docs_dir, batch_size: int = 100) -> None:
    index = get_index()
    records = []
    
    for path in sorted(folder.iterdir()):
        print(path)
        if path.suffix.lower() not in {'.pdf'}:
            continue
        for page, text in load_pages(path):
            for j, c in enumerate(chunk(text)):
                if c.strip():
                    records.append(
                        {"id": f"{path.stem}-p{page}-c{j}", "text": c, "source": path.name, "page": page}
                        
                    )
    if not records:
        print(f"No documents found in {folder}")
    
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        vectors = [embed(r["text"]) for r in batch]
        print(batch)
        index.upsert(
            vectors=[
                {"id": r["id"], "values": v, "metadata" : {"text": r["text"], "source": r["source"], "page": r["page"]}} for r, v in zip(batch, vectors)
            ]
        )
        print(f"upserted i")
        
    print(index.describe_index_stats())
    
    
if __name__ == "__main__":
    ingest()

