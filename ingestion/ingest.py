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
        "year": "2022",
        "title":"The impact of medically tailored meals and nutrition therapy on biometric and dietary outcomes among food insecure patients with congestive heart failure: a matched cohort study",
        "author":"Lauren Belak, Caroline Owens, Margaret Smith, Eric Calloway, Laura Samnadda, Heartley Egwuogu and Stacie Schmidt"
    },
    "Association_Between_Receipt_of_a_Medically_Tailore.pdf": {
        "doc_id": "DOC002",
        "source_type": "peer_reviewed_study",
        "program_type": "MTM",
        "population": "multi_condition",
        "outcome_domains": "hospitalization,SNF_admissions,cost",
        "evidence_strength": "strong",
        "geography": "MA",
        "year": "2019",
        "title":"Association Between Receipt of a Medically Tailored Meal Program and Health Care Use",
        "author":"Seth A. Berkowitz, MD, MPH; Jean Terranova, JD; Liisa Randall, PhD; Kevin Cranston, MDiv; David B.Waters, MA; John Hsu, MD, MBA, MSCE"
    },
    "FIMC-Tufts-FollowUpCMS-CMMI-Final.pdf": {
        "doc_id": "DOC003",
        "source_type": "policy_synthesis",
        "program_type": "MTM",
        "population": "general",
        "outcome_domains": "cost,hospitalization,implementation",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2024",
        "title":"Implementation Considerations for Medically Tailored Meals",
        "author":"Food Is Medicine Coalition (FIMC) and the Tufts Friedman School for Nutrition Science and Policy"
    },
    "hager_2022_oi_221048_1668446022.19737.pdf": {
        "doc_id": "DOC004",
        "source_type": "modeling_study",
        "program_type": "MTM",
        "population": "medicaid_medicare_private",
        "outcome_domains": "hospitalization,cost,cost_effectiveness",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2022",
        "title":"Association of National Expansion of Insurance Coverage of Medically Tailored Meals With Estimated Hospitalizations and Health Care Expenditures in the US",
        "author":"Kurt Hager, MS; Frederick P. Cudhea, PhD; John B.Wong, MD; Seth A. Berkowitz, MD, MPH; Sarah Downer, JD; Brianna N. Lauren, BS; Dariush Mozaffarian, MD, DrPH"
    },
    "hunger-health-impact-poverty-food-insecurity-health-well-being.pdf": {
        "doc_id": "DOC005",
        "source_type": "advocacy_org",
        "program_type": "food_insecurity_general",
        "population": "general",
        "outcome_domains": "SDOH,nutrition,chronic_disease",
        "evidence_strength": "weak_to_moderate",
        "geography": "national",
        "year": "2023",
        "title":"The Impact of Poverty, Food Insecurity, and Poor Nutrition on Health and Well-Being",
        "author":"Heather Hartline-Grafton, Dr.PH., R.D."
    },
    "nihms-1911064.pdf": {
        "doc_id": "DOC006",
        "source_type": "peer_reviewed_study",
        "program_type": "produce_prescription",
        "population": "general",
        "outcome_domains": "cardiometabolic_risk,food_security,diet_quality,HbA1c",
        "evidence_strength": "moderate",
        "geography": "national",
        "year": "2023",
        "title":"The Impact of Produce Prescriptions on Diet, Food Security and Cardiometabolic Health Outcomes: A Multi-Site Evaluation of Nine Produce Prescription Programs in the U.S.",
        "author":"Kurt Hager, PhD, MS, Mengxi Du, MS MPH, Zhongyu Li, MSPH, Dariush Mozaffarian, MD DrPH, Kenneth Chui, PhD, Peilin Shi, PhD, Brent Ling, MSPH, Sean B. Cash, PhD, Sara C. Folta, PhD, Fang Fang Zhang, MD PhD"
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
        metadatas = [{**chunk.metadata, "text": chunk.page_content} for chunk in batch]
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