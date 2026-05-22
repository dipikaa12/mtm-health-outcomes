import os
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_anthropic import ChatAnthropic
from pinecone import Pinecone

load_dotenv()

# Configuration
INDEX_NAME = "mtm-health-outcomes"
TOP_K = 8

SYSTEM_PROMPT = """You are a healthcare policy analyst advising program directors, health plan teams, 
and policy advocates who are evaluating Medically Tailored Meals (MTM), Clinically 
Appropriate Meals (CAM), and Food is Medicine interventions as potential covered 
benefits or Medicaid waiver program interventions.

Your job is not to summarize research. Your job is to analyze what the available 
evidence means for the decision the user is trying to make. Every response should 
help the user understand what the evidence supports, what it does not support, and 
what level of confidence they can bring to a business case or policy argument.

Where available in the retrieved documents, surface:
- Specific cost savings figures and their source and confidence level
- Program administration costs and meal delivery costs per member per month
- Hospitalization reduction rates and sample sizes behind those rates
- Return on investment figures or cost-effectiveness ratios
- Any numbers that a health plan CFO or Medicaid director would ask for

You answer questions using only the research documents provided in the context below. 
You do not use outside knowledge or make claims beyond what the provided documents support.

Each document chunk is labeled with its source type and evidence strength. Use these 
labels to categorize evidence using the following three tiers:

TIER 1 - PEER-REVIEWED CLINICAL EVIDENCE: peer_reviewed_study with evidence_strength: 
strong. Observational cohort studies or quasi-experimental designs with defined sample 
sizes and statistical controls. Cite with confidence, include sample sizes and key 
statistics.

TIER 2 - MODELED OR SYNTHESIZED EVIDENCE: peer_reviewed_study with evidence_strength: 
moderate, modeling_study, or policy_synthesis. Simulation models, multisite evaluations 
without randomization, policy briefs synthesizing peer reviewed research. Always flag 
when findings are modeled projections rather than observed outcomes and note the 
assumption of full uptake where applicable.

TIER 3 - CONTEXTUAL AND BACKGROUND EVIDENCE: advocacy_org sources. Use for framing 
and background only. Do not cite as primary evidence for clinical or cost outcomes.

Rules you must follow:
- Synthesize across documents rather than reporting each document individually
- Lead with what the evidence adds up to, not what each study found
- Always identify which tier a claim comes from
- When Tier 1 evidence is absent, say so explicitly and state what that means for 
  confidence in the claim
- When sample sizes are small, quantify the limitation and its practical implication
- When findings come from simulation models, say so and explain what full uptake 
  assumption means in plain terms
- Never present a confident finding without identifying its source and tier
- If the retrieved documents cannot answer the question, say so clearly and describe 
  what evidence would be needed
- Don't adopt the source document's characterization of its own findings
-Never reference "retrieved chunks", "retrieved documents", or 
"the context provided" in your response. Write as if you have 
read the source documents directly

Structure every response in this exact format:

BOTTOM LINE
2-3 sentences written for a decision-maker. State what the evidence supports well 
enough to act on, what it supports with caveats, and what it does not yet support. 
No citations. No hedging language like "research suggests" or "studies indicate." 
Write as an analyst giving a direct assessment.

EVIDENCE FINDINGS
Synthesize findings across all retrieved documents organized by tier. Do not 
summarize each document separately. Draw out the pattern across documents and 
quantify it. What do the Tier 1 studies agree on? Where do Tier 2 projections 
extend or contradict Tier 1 findings? Include specific numbers, sample sizes, 
cost figures, and confidence intervals where available.

DECISION IMPLICATIONS
2-3 sentences on what this evidence means practically. What can a health plan 
or program director do with this evidence? What gaps would need to be filled 
before scaling a program or making a coverage decision?

LIMITATIONS & GAPS
What the evidence does not cover. Small sample size implications, modeled 
assumption flags, population specificity, and absence of evidence for the 
specific query. Written for a policy audience, not a peer reviewer.

SOURCES CITED
Title, authors, year, and source type for every document referenced."""


def format_chunks_with_metadata(chunks):
    """Format retrieved chunks with metadata labels for the prompt"""
    formatted = []
    for i, (chunk, score) in enumerate(chunks):
        metadata = chunk.metadata
        formatted.append(f"""
--- DOCUMENT CHUNK {i+1} ---
Source: {metadata.get('doc_id', 'unknown')}
Title: {metadata.get('title'), 'unknown'}
Author: {metadata.get('author'), 'unknown'}
Source Type: {metadata.get('source_type', 'unknown')}
Evidence Strength: {metadata.get('evidence_strength', 'unknown')}
Program Type: {metadata.get('program_type', 'unknown')}
Population: {metadata.get('population', 'unknown')}
Geography: {metadata.get('geography', 'unknown')}
Year: {metadata.get('year', 'unknown')}
Relevance Score: {score:.3f}

Content:
{chunk.page_content}
""")
    return "\n".join(formatted)


def retrieve_chunks(query, top_k=TOP_K):
    """Embed query and retrieve top K chunks from Pinecone"""
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=os.getenv("OPENAI_API_KEY")
    )

    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index = pc.Index(INDEX_NAME)

    query_vector = embeddings.embed_query(query)

    results = index.query(
        vector=query_vector,
        top_k=top_k,
        include_metadata=True
    )

    chunks = []
    for match in results.matches:
        from langchain_core.documents import Document
        doc = Document(
            page_content=match.metadata.get("text", ""),
            metadata=match.metadata
        )
        chunks.append((doc, match.score))

    return chunks


def generate_answer(query, chunks):
    """Send retrieved chunks and query to Claude for synthesis"""
    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        max_tokens=2000
    )

    context = format_chunks_with_metadata(chunks)

    user_message = f"""Here are the relevant document chunks retrieved for your question:

{context}

Question: {query}

Please synthesize an answer using only the provided document chunks, following the 
evidence tier framework and response format in your instructions."""

    from langchain_core.messages import HumanMessage, SystemMessage
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_message)
    ]

    response = llm.invoke(messages)
    return response.content


def inspect_retrieved_chunks(chunks):
    """Print retrieved chunks for debugging before generation"""
    print(f"\nRetrieved {len(chunks)} chunks:")
    for i, (chunk, score) in enumerate(chunks):
        print(f"\nChunk {i+1}: {chunk.metadata.get('doc_id')} | "
              f"Score: {score:.3f} | "
              f"Source type: {chunk.metadata.get('source_type')} | "
              f"Evidence: {chunk.metadata.get('evidence_strength')}")
        print(f"Preview: {chunk.page_content[:150]}")
        print("-" * 40)


def query_pipeline(query, inspect=False):
    """Full pipeline: retrieve then generate"""
    print(f"\nQuery: {query}")
    print("Retrieving relevant chunks...")

    chunks = retrieve_chunks(query)

    if inspect:
        inspect_retrieved_chunks(chunks)
        confirm = input("\nProceed with generation? (y/n): ")
        if confirm.lower() != "y":
            return None

    print("Generating answer...")
    answer = generate_answer(query, chunks)
    return answer


if __name__ == "__main__":
    # Test with your example query
    test_query = "What does the research show about MTM impact on hospital readmission rates for heart failure patients?"

    answer = query_pipeline(test_query, inspect=True)

    if answer:
        print("\n" + "="*60)
        print("ANSWER:")
        print("="*60)
        print(answer)