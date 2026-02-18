import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from typing import List
from app.utils.config import get_settings
from app.utils.logger import setup_logger

settings = get_settings()
logger = setup_logger("rag_vector")

class VectorService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
        self.collection = self.client.get_or_create_collection(name="botgpt_docs")
        self.embeddings = OpenAIEmbeddings(api_key=settings.OPENAI_API_KEY)

    def add_documents(self, documents: List[str], metadatas: List[dict]):
        """
        Embeds and adds documents to ChromaDB.
        """
        if not documents:
            return
            
        # Generate embeddings
        embeddings = self.embeddings.embed_documents(documents)
        
        # Add to Chroma
        ids = [str(i) for i in range(len(documents))] # Simple ID generation for demo
        # In prod, use UUIDs or hash of content
        import uuid
        ids = [str(uuid.uuid4()) for _ in documents]

        self.collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        logger.info(f"Added {len(documents)} documents to ChromaDB.")

    def query(self, query_text: str, n_results: int = 5) -> List[str]:
        """
        Retrieves top-k relevant documents.
        """
        query_embedding = self.embeddings.embed_query(query_text)
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        if results and results['documents']:
            return results['documents'][0]
        return []

# Singleton instance
vector_service = VectorService()
