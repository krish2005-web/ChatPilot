from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

from sqlalchemy.orm import Session
from app.models.documents_chunk import DocumentChunk


                         
embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


                     
def extract_pdf_text(file_path: str):

    loader = PyPDFLoader(file_path)

    documents = loader.load()

    return documents


                           
def split_pdf_text(documents):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    return chunks


                        
def generate_embeddings(chunks):

    texts = []

    for chunk in chunks:
        texts.append(chunk.page_content)

    embeddings = embedding_model.embed_documents(texts)

    return embeddings


                               
def save_chunks(db: Session, document_id: int, chunks, embeddings):

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count mismatch")

    for index in range(len(chunks)):

        new_chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=chunks[index].page_content,
            page_number=chunks[index].metadata.get("page", 0) + 1,
            embedding=embeddings[index]
        )

        db.add(new_chunk)

    return len(chunks)