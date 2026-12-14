"""
CounselBot Component 2: Hybrid RAG

Dense + BM25 sparse retrieval with access control filtering.
"""

# type: ignore
# pyright: reportMissingImports=false

from functools import lru_cache
from pathlib import Path

from qdrant_client import QdrantClient, models
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from langchain_qdrant import QdrantVectorStore, RetrievalMode, FastEmbedSparse
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document


# Configuration
QDRANT_PATH = str(Path(__file__).resolve().parent / "qdrant_storage")
COLLECTION_NAME = "veridian_legal"
DENSE_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DENSE_VECTOR_SIZE = 384  # all-MiniLM-L6-v2 produces 384-dim vectors
DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "bm25"
METADATA_KEY = "metadata"  # langchain-qdrant stores Document.metadata under this payload key

# Role-based collection access (from PDF table)
ROLE_COLLECTIONS = {
    "general_counsel": ["general", "contracts", "litigation", "compliance", "ip"],
    "corporate_counsel": ["general", "contracts", "ip"],
    "litigation_counsel": ["general", "litigation", "ip"],
    "compliance_officer": ["general", "compliance"],
    "paralegal": ["general", "contracts"],
}


@lru_cache(maxsize=1)
def initialize_qdrant() -> QdrantClient:
    """
    Initialize Qdrant client with local storage.

    Cached: local Qdrant allows only one client per storage folder.

    Returns:
        QdrantClient instance
    """
    client = QdrantClient(path=QDRANT_PATH)
    return client


def create_collection(client: QdrantClient, collection_name: str = COLLECTION_NAME):
    """
    Create Qdrant collection with dense + sparse vector support.

    Args:
        client: QdrantClient instance
        collection_name: Name of the collection
    """
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config={
                DENSE_VECTOR_NAME: VectorParams(size=DENSE_VECTOR_SIZE, distance=Distance.COSINE)
            },
            sparse_vectors_config={
                SPARSE_VECTOR_NAME: SparseVectorParams(modifier=models.Modifier.IDF)  # BM25
            },
        )
        print(f"Created collection: {collection_name}")
    except Exception as e:
        if "already exists" in str(e).lower():
            print(f"Collection {collection_name} already exists")
        else:
            raise


@lru_cache(maxsize=1)
def get_dense_embeddings() -> HuggingFaceEmbeddings:
    """
    Get dense embeddings model.

    Returns:
        HuggingFaceEmbeddings instance
    """
    return HuggingFaceEmbeddings(model_name=DENSE_EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def get_sparse_embeddings() -> FastEmbedSparse:
    """
    Get BM25 sparse embeddings model.

    Returns:
        FastEmbedSparse instance
    """
    return FastEmbedSparse(model_name="Qdrant/bm25")


def build_access_filter(role: str, matters: list[str]) -> models.Filter:
    """
    Build Qdrant filter for access control.

    Access rules:
    - Collection must be in role's allowed collections
    - access_roles must contain the user's role
    - matter_id must be "NONE" OR in user's matters list

    Args:
        role: User's role (e.g., "general_counsel")
        matters: List of matter IDs user can access, or ["*"] for all

    Returns:
        Qdrant Filter, applied inside the query (to both dense and sparse branches)
    """
    allowed_collections = ROLE_COLLECTIONS.get(role, [])

    conditions = [
        # 1. Collection filter
        models.FieldCondition(
            key=f"{METADATA_KEY}.collection",
            match=models.MatchAny(any=allowed_collections or ["__none__"]),
        ),
        # 2. Role filter - access_roles must contain user's role
        models.FieldCondition(
            key=f"{METADATA_KEY}.access_roles",
            match=models.MatchValue(value=role),
        ),
    ]

    # 3. Matter filter ("*" = all matters)
    if "*" not in matters:
        visible_matters = ["NONE"] + [m for m in matters if m != "NONE"]
        conditions.append(
            models.FieldCondition(
                key=f"{METADATA_KEY}.matter_id",
                match=models.MatchAny(any=visible_matters),
            )
        )

    return models.Filter(must=conditions)


@lru_cache(maxsize=4)
def get_vectorstore(collection_name: str = COLLECTION_NAME) -> QdrantVectorStore:
    """Hybrid (dense + BM25) vector store over the given collection."""
    return QdrantVectorStore(
        client=initialize_qdrant(),
        collection_name=collection_name,
        embedding=get_dense_embeddings(),
        sparse_embedding=get_sparse_embeddings(),
        retrieval_mode=RetrievalMode.HYBRID,
        vector_name=DENSE_VECTOR_NAME,
        sparse_vector_name=SPARSE_VECTOR_NAME,
        metadata_payload_key=METADATA_KEY,
    )


def index_chunks(chunks: list[dict], collection_name: str = COLLECTION_NAME):
    """
    Index chunks into Qdrant vector store with dense + sparse vectors.

    This is the storage step that writes to the database. It:
    1. Creates/initializes the Qdrant collection with dense (384-dim) and BM25 sparse vector configs
    2. Converts chunk dicts to LangChain Documents with metadata
    3. Generates embeddings (dense via sentence-transformers, sparse via FastEmbed BM25)
    4. Stores all vectors and metadata in Qdrant for hybrid retrieval

    Args:
        chunks: List of chunk dicts from Component 1 (problem_1/ingestion.py)
                Each chunk must have: chunk_text, metadata (source_document, collection,
                access_roles, matter_id, section_title, chunk_type)
        collection_name: Name of the Qdrant collection to store chunks in

    Returns:
        QdrantVectorStore instance configured for hybrid retrieval
    """
    client = initialize_qdrant()
    # Recreate so re-running ingestion doesn't duplicate chunks
    if client.collection_exists(collection_name):
        client.delete_collection(collection_name)
    create_collection(client, collection_name)
    # On Windows, local Qdrant can fail to remove the old storage file, so old points come back: clear them too
    if client.count(collection_name).count:
        client.delete(collection_name, points_selector=models.FilterSelector(filter=models.Filter()))

    # Convert chunk dicts to LangChain Documents with full metadata
    documents = []
    for i, chunk in enumerate(chunks):
        # Contextual header: every chunk names its document, so a question about "the Meridian memo"
        # matches the memo's content sections, not just its title-page fragments.
        doc_title = Path(chunk["metadata"]["source_document"]).stem.replace("_", " ")
        doc = Document(
            page_content=f"[{doc_title}]\n{chunk['chunk_text']}",
            metadata={
                "source_document": chunk["metadata"]["source_document"],
                "collection": chunk["metadata"]["collection"],
                "access_roles": chunk["metadata"]["access_roles"],
                "matter_id": chunk["metadata"]["matter_id"],
                "section_title": chunk["metadata"]["section_title"],
                "chunk_type": chunk["metadata"]["chunk_type"],
                "chunk_id": str(i),  # Unique ID for each chunk
            }
        )
        documents.append(doc)

    # Store dense + BM25 sparse vectors in Qdrant for hybrid retrieval
    vectorstore = get_vectorstore(collection_name)
    vectorstore.add_documents(documents)

    print(f"Indexed {len(documents)} chunks into {collection_name}")
    return vectorstore


def hybrid_retrieve(
    query: str,
    role: str,
    matters: list[str],
    top_k: int = 10,
    collection_name: str = COLLECTION_NAME,
) -> list[Document]:
    """
    Perform hybrid retrieval with access control.

    Args:
        query: User's question
        role: User's role
        matters: List of matter IDs user can access
        top_k: Number of results to return
        collection_name: Qdrant collection name

    Returns:
        List of relevant Documents (filtered by access)
    """
    # Build access filter
    access_filter = build_access_filter(role, matters)

    vectorstore = get_vectorstore(collection_name)

    # Retrieve with filter applied at query level
    retriever = vectorstore.as_retriever(
        search_kwargs={
            "k": top_k,
            "filter": access_filter,
        }
    )

    results = retriever.invoke(query)
    return results
