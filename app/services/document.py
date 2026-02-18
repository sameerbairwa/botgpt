from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.rag.vector import vector_service

class DocumentService:
    def ingest_text(self, content: str, source_name: str):
        """
        Chunks and indexes text content.
        """
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        chunks = splitter.split_text(content)
        
        metadatas = [{"source": source_name, "chunk_index": i} for i in range(len(chunks))]
        
        vector_service.add_documents(chunks, metadatas)
        return len(chunks)

document_service = DocumentService()
