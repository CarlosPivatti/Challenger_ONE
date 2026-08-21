from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INDEX_DIR = Path(__file__).resolve().parent.parent / "vector_db" / "faiss_index"
SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


def load_documents():
    documents = []
    files = sorted(
        path
        for path in DATA_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    for path in files:
        if path.suffix.lower() == ".pdf":
            loaded = PyPDFLoader(str(path)).load()
        else:
            loaded = TextLoader(str(path), encoding="utf-8").load()

        for document in loaded:
            document.metadata.update(
                {
                    "source_file": path.name,
                    "source_path": str(path.relative_to(DATA_DIR)),
                    "file_type": path.suffix.lower().lstrip("."),
                }
            )
        documents.extend(loaded)

    if not documents:
        raise FileNotFoundError(
            f"Nenhum documento PDF ou TXT encontrado em {DATA_DIR}."
        )
    return documents


def ingest_docs():
    print(f"Carregando documentos de {DATA_DIR}...")
    documents = load_documents()
    print(f"Documentos carregados: {len(documents)} páginas/arquivos")

    print("Dividindo documentos em chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=700, chunk_overlap=100
    )
    texts = text_splitter.split_documents(documents)
    print(f"Chunks criados: {len(texts)}")

    print("Criando embeddings (Hugging Face)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    print(f"Salvando no FAISS em {INDEX_DIR}...")
    vector_db = FAISS.from_documents(texts, embeddings)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    vector_db.save_local(str(INDEX_DIR))
    print("Indexação concluída com sucesso!")


if __name__ == "__main__":
    ingest_docs()
