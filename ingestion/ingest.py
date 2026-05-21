import os 
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from pinecone import Pinecone
import tiktoken

load_dotenv()

# Configuration
PDF_DIR = "data/pdfs"
INDEX_NAME = "mtm-health-outcomes"
CHUNK_SIZE = 600
CHUNK_OVERLAP = 75

# Metadata for each document - matches your Phase 1 spreadsheet
DOC_METADATA = {
    "40795_2022_Article_602.pdf": {
        "doc_id": "DOC001",
        "source_type": "peer_reviewed_study",
        "program_type": "MTM",
        "population": "heart_failure",
        "outcome_domains": "biometric,dietary,hospitalization",
        "evidence_strength": "strong",
        "geography": "MA",
        "year": "2022"
    },
    "Association_Between_Receipt_of_a_Medically_Tailore.pdf": {
        "doc_id": "DOC002",
        "source_type": "peer_reviewed_study",
        "program_type": "MTM",
        "population": "multi_condition",
        "outcome_domains": "hospitalization,SNF_admissions,cost",
        "evidence_strength": "strong",
        "geography": "MA",
        "year": "2019"
    },
    "FIMC-Tufts-FollowUpCMS-CMMI-Final.pdf": {
        "doc_id": "DOC003",
        "source_type": "policy_synthesis",
        "program_type": "MTM",
        "population": "general",
        "outcome_domains": "cost,hospitalization,implementation",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2024"
    },
    "hager_2022_oi_221048_1668446022.19737.pdf": {
        "doc_id": "DOC004",
        "source_type": "modeling_study",
        "program_type": "MTM",
        "population": "medicaid_medicare_private",
        "outcome_domains": "hospitalization,cost,cost_effectiveness",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2022"
    },
    "hunger-health-impact-poverty-food-insecurity-health-well-being.pdf": {
        "doc_id": "DOC005",
        "source_type": "advocacy_org",
        "program_type": "food_insecurity_general",
        "population": "general",
        "outcome_domains": "SDOH,nutrition,chronic_disease",
        "evidence_strength": "weak_to_moderate",
        "geography": "national",
        "year": "2023"
    },
    "nihms-1911064.pdf": {
        "doc_id": "DOC006",
        "source_type": "peer_reviewed_study",
        "program_type": "produce_prescription",
        "population": "general",
        "outcome_domains": "cardiometabolic_risk,food_security,diet_quality,HbA1c",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2023"
    }
}

def load_and_chunk_pdfs():
    all_chunks = []
    
    for filename, metadata in DOC_METADATA.items():
        filepath = os.path.join(PDF_DIR, filename)
        
        if not os.path.exists(filepath):
            print(f"WARNING: {filename} not found, skipping")
            continue
            
        print(f"Loading {filename}...")
        loader = PyPDFLoader(filepath)
        pages = loader.load()
        
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            length_function=len,
        )
        
        chunks = splitter.split_documents(pages)
        
        # Attach metadata to each chunk
        for i, chunk in enumerate(chunks):
            chunk.metadata.update(metadata)
            chunk.metadata["chunk_id"] = f"{metadata['doc_id']}_chunk_{i}"
            chunk.metadata["source_file"] = filename
        
        print(f"  {filename}: {len(pages)} pages, {len(chunks)} chunks")
        all_chunks.extend(chunks)
    
    return all_chunks

def embed_and_store(chunks):
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=os.getenv("OPENAI_API_KEY")
    )
    
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index = pc.Index(INDEX_NAME)
    
    batch_size = 50
    total = len(chunks)
    
    for i in range(0, total, batch_size):
        batch = chunks[i:i + batch_size]
        
        texts = [chunk.page_content for chunk in batch]
        metadatas = [chunk.metadata for chunk in batch]
        ids = [chunk.metadata["chunk_id"] for chunk in batch]
        
        print(f"Embedding and storing batch {i//batch_size + 1} of {(total//batch_size) + 1}...")
        
        vectors = embeddings.embed_documents(texts)
        
        pinecone_vectors = [
            {
                "id": ids[j],
                "values": vectors[j],
                "metadata": metadatas[j]
            }
            for j in range(len(batch))
        ]
        
        index.upsert(vectors=pinecone_vectors)
    
    print(f"Done. {total} chunks stored in Pinecone.")

def inspect_chunks(chunks, sample_size=3):
    print(f"\nTotal chunks: {len(chunks)}")
    print(f"\nSample chunks for inspection:")
    for chunk in chunks[:sample_size]:
        print(f"\nDoc: {chunk.metadata['doc_id']}")
        print(f"Chunk ID: {chunk.metadata['chunk_id']}")
        print(f"Text preview: {chunk.page_content[:200]}")
        print("-" * 50)

if __name__ == "__main__":
    print("Starting ingestion pipeline...")
    
    chunks = load_and_chunk_pdfs()
    
    # Inspect before embedding - verify text quality
    inspect_chunks(chunks)
    
    confirm = input(f"\nProceed with embedding {len(chunks)} chunks? (y/n): ")
    if confirm.lower() == "y":
        embed_and_store(chunks)
    else:
        print("Aborted.")