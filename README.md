# MTM Health Outcomes Research Tool

## The Problem

Working on operational workflows for MTM and food prescription programs gave 
me direct exposure to a gap that program directors face regularly: the 
evidence behind Food as Medicine programs exists, but it is scattered 
across peer-reviewed studies, government evaluations, and policy 
syntheses that are not easy to surface or compare. When a health plan 
director needs to build a business case for MTM coverage, they are not 
looking for a literature review. They need to know what the evidence 
supports, how confident they can be in it, and what it means for a 
coverage or program decision.

This tool exists to close that gap.

---

## What It Does

A decision-support tool for health plan program operators and directors 
evaluating Medically Tailored Meals (MTM), Clinically Appropriate Meals 
(CAM), and food prescription programs as covered benefits under Medicare 
Advantage plans or Medicaid waivers including Section 1115.

The tool analyzes evidence-based studies and surfaces findings as 
structured, cited analysis organized by evidence strength. The goal is 
not to summarize research. The goal is to help a program director or 
health plan CFO understand what the evidence supports well enough to 
act on, what it supports with caveats, and where the gaps are.

---

## Why RAG

The domain requires trusted, cited evidence. A general-purpose LLM 
answering questions about MTM outcomes will draw on training data of 
unknown provenance and present findings without flagging their 
methodological strength. RAG grounds every response in a specific, 
curated corpus where each document has been selected and classified 
before ingestion. This means every claim traces back to a source, and 
the tool can be explicit about what the evidence does and does not 
support.

---

## Key Product Decisions

**Why evidence tiers?**
The corpus spans peer-reviewed clinical studies, national simulation 
models, policy syntheses, and advocacy reports. These are not equivalent 
evidence. A matched cohort study of 1,020 patients and a simulation 
model projecting $13.6 billion in national savings under full uptake 
tell fundamentally different stories about confidence. A tool that 
presents them as equivalent evidence produces analysis that fails CFO 
scrutiny. The three-tier framework forces the response to communicate 
that distinction on every query:

- Tier 1: Peer-reviewed clinical evidence, strong evidence strength
- Tier 2: Modeled or synthesized evidence, moderate evidence strength  
- Tier 3: Contextual and background evidence, weak to moderate

**Why a custom prompt instead of default LangChain RetrievalQA?**
LangChain's default RetrievalQA chain returns a synthesized answer. It 
does not differentiate evidence quality, flag thin evidence, or 
structure output for a decision-making audience. A custom prompt gives 
explicit control over how Claude handles mixed or conflicting evidence, 
enforces the evidence tier framework, and instructs the model to respond 
as an analytical advisor rather than a research summarizer. The core product decision was designing retrieval and prompting behavior around evidence qualification rather than answer fluency.

**Why metadata?**
Each chunk stored in Pinecone carries structured metadata: source type, 
evidence strength, program type, population, outcome domains, geography, 
and year. This metadata is injected into the prompt alongside each 
retrieved chunk. Without it, Claude infers evidence quality from text 
content alone, which is unreliable. With it, the model has explicit 
signal about the nature of each source and can apply the tier framework 
accurately.

**Why this corpus?**
Six documents were selected to cover distinct evidence types rather than 
maximize document count. Each document was assessed for PDF quality, 
deduplication risk, and whether it contained actual outcome data before 
inclusion. Documents that covered only policy context without outcome 
data were excluded. The corpus covers two peer-reviewed clinical studies, 
one produce prescription multisite evaluation, one national simulation 
model, one policy synthesis, and one SDOH background report.

---

## Corpus

| Document | Authors | Year | Source Type | Evidence Strength |
|----------|---------|------|-------------|-------------------|
| MTM and Nutrition Therapy in CHF Patients | Belak et al. | 2022 | Peer-reviewed study | Strong |
| MTM Program Receipt and Health Care Use | Berkowitz et al. | 2019 | Peer-reviewed study | Strong |
| Impact of Produce Prescriptions on Cardiometabolic Health | Hager et al. | 2023 | Peer-reviewed study | Moderate |
| National Expansion of MTM Coverage | Hager et al. | 2022 | Modeling study | Moderate |
| Implementation Considerations for MTM | FIMC/Tufts | 2024 | Policy synthesis | Moderate |
| Impact of Poverty and Food Insecurity on Health | FRAC | 2023 | Advocacy org | Weak to moderate |

---

## Tech Stack

- **Orchestration**: LangChain
- **Vector database**: Pinecone
- **Embeddings**: OpenAI text-embedding-3-small
- **Generation**: Anthropic Claude API (claude-sonnet-4-6)
- **Frontend**: Streamlit
- **Corpus format**: PDF

---

## How to Run

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Create a `.env` file with the following keys:
4. Add corpus PDFs to `data/pdfs/`
5. Run ingestion: `python ingestion/ingest.py`
6. Launch the app: `streamlit run app/streamlit_app.py`

---

## Known Limitations

- **Small corpus**: Six documents is sufficient for Phase 1 but limits 
  coverage of some query domains
- **Geography**: Clinical evidence is concentrated in Massachusetts, 
  which has mature MTM infrastructure. Findings may not generalize 
  directly to other states
- **Sample size variance**: Studies range from 32 to 6.3 million 
  participants. The tool flags small sample limitations in responses 
  but users should weight findings accordingly
- **Fixed-size chunking**: Mixed PDF documents with dense tables do not 
  chunk cleanly at fixed token counts, which can separate findings from 
  their statistical context
- **Full uptake assumption**: The $13.6B national savings projection 
  assumes 100% enrollment among eligible populations. The tool flags 
  this in every relevant response

## Phase 2 Roadmap

- Corpus expansion as state-level Medicaid evaluation data becomes 
  available
- Semantic chunking to improve extraction quality on table-heavy PDFs
- Maximum chunks per document retrieval limit to prevent single-document 
  dominance in results
- Query evaluation framework to systematically test retrieval quality