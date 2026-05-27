import streamlit as st
import sys
import os
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from collections import Counter

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retrieval.chain import query_pipeline, retrieve_chunks
from app.corpus_metadata import (
    DOCUMENTS, TIER_LABELS, TIER_COLORS,
    OUTCOME_DOMAIN_LABELS, POPULATION_LABELS
)

st.set_page_config(
    page_title="MTM Health Outcomes Research Tool",
    page_icon="🥗",
    layout="wide"
)

st.title("🥗 MTM Health Outcomes Research Tool")
st.markdown(
    "Evidence synthesis for Medically Tailored Meals (MTM), "
    "Clinically Appropriate Meals (CAM), and Food is Medicine interventions."
)
st.divider()

# Tabs
tab1, tab2, tab3 = st.tabs([
    "🔍 Query & Analysis",
    "📊 Evidence Corpus",
    "📄 Document Excerpts"
])

# ── TAB 1: QUERY & ANALYSIS ──────────────────────────────────────────────────
with tab1:
    col_main, col_sidebar = st.columns([3, 1])

    with col_sidebar:
        st.markdown("### Example Queries")
        example_queries = [
            "What does the research show about MTM impact on hospital readmission rates for heart failure patients?",
            "What is the evidence for cost savings from MTM programs?",
            "What does the research show about produce prescriptions and cardiometabolic outcomes?",
            "What are the SDOH impacts of food insecurity on health outcomes?",
            "What evidence supports MTM coverage under Medicaid waiver programs?"
        ]
        for i, query in enumerate(example_queries):
            if st.button(query, use_container_width=True, key=f"btn_{i}_{query[:30]}"):
                st.session_state.selected_query = query
                st.rerun()

    with col_main:
        query_input = st.text_area(
            "Enter your research question:",
            value=st.session_state.get("selected_query", ""),
            height=100,
            placeholder="e.g. What does the research show about MTM impact on hospital readmission rates?"
        )

        run_button = st.button("Analyze", type="primary")

        if run_button and query_input.strip():
            with st.spinner("Retrieving evidence and generating analysis..."):
                chunks = retrieve_chunks(query_input)
                answer = query_pipeline(query_input)
                st.session_state.last_chunks = chunks
                st.session_state.last_answer = answer

            if answer:
                sections = [
                    "BOTTOM LINE",
                    "EVIDENCE FINDINGS",
                    "DECISION IMPLICATIONS",
                    "LIMITATIONS & GAPS",
                    "SOURCES CITED"
                ]

                section_icons = {
                    "BOTTOM LINE": "🎯",
                    "EVIDENCE FINDINGS": "🔬",
                    "DECISION IMPLICATIONS": "💡",
                    "LIMITATIONS & GAPS": "⚠️",
                    "SOURCES CITED": "📚"
                }

                current_section = None
                section_content = {}
                current_content = []

                for line in answer.split("\n"):
                    matched = False
                    for section_name in sections:
                        if section_name in line.upper():
                            if current_section:
                                section_content[current_section] = "\n".join(
                                    current_content).strip()
                            current_section = section_name
                            current_content = []
                            matched = True
                            break
                    if not matched and current_section:
                        current_content.append(line)

                if current_section:
                    section_content[current_section] = "\n".join(
                        current_content).strip()

                for section_name in sections:
                    if section_name in section_content and section_content[section_name]:
                        st.subheader(
                            f"{section_icons[section_name]} {section_name}")
                        st.markdown(section_content[section_name])
                        st.divider()

        elif run_button and not query_input.strip():
            st.warning("Please enter a research question.")

# ── TAB 2: EVIDENCE CORPUS ───────────────────────────────────────────────────
with tab2:
    st.markdown("### Evidence Base Overview")
    st.caption(
        "These charts reflect the six documents in the current corpus. "
        "Updated in corpus_metadata.py when documents are added."
    )

    def build_tier_donut():
        tier_counts = Counter(
            TIER_LABELS[d["evidence_tier"]] for d in DOCUMENTS
        )
        fig = go.Figure(go.Pie(
            labels=list(tier_counts.keys()),
            values=list(tier_counts.values()),
            hole=0.5,
            marker_colors=[
                TIER_COLORS[k] for k in TIER_COLORS
                if TIER_LABELS[k] in tier_counts
            ],
            hovertemplate="%{label}: %{value} document(s)<extra></extra>"
        ))
        fig.update_layout(
            title="Evidence Tier Distribution",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            legend=dict(orientation="h", yanchor="bottom",
                       y=-0.3, xanchor="left", x=0)
        )
        return fig

    def build_program_type_chart():
        program_counts = Counter(d["program_type"] for d in DOCUMENTS)
        labels = list(program_counts.keys())
        counts = list(program_counts.values())

        fig = go.Figure(go.Bar(
            x=labels,
            y=counts,
            marker_color=[TIER_COLORS[1], TIER_COLORS[2], TIER_COLORS[3]],
            hovertemplate="%{x}: %{y} document(s)<extra></extra>"
        ))
        fig.update_layout(
            title="Program Type Coverage",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            yaxis=dict(title="Number of Documents", dtick=1)
        )
        return fig
    
    def build_population_chart():
        condition_counts = Counter()
        condition_tiers = {}

        for doc in DOCUMENTS:
            for pop in doc["population"]:
                if pop != "general":
                    condition_counts[pop] += 1
                    if pop not in condition_tiers:
                        condition_tiers[pop] = doc["evidence_tier"]
                    else:
                        condition_tiers[pop] = min(
                            condition_tiers[pop], doc["evidence_tier"])

        conditions = list(condition_counts.keys())
        counts = [condition_counts[c] for c in conditions]
        labels = [POPULATION_LABELS.get(c, c) for c in conditions]
        colors = [TIER_COLORS[condition_tiers[c]] for c in conditions]

        fig = go.Figure(go.Bar(
            x=counts,
            y=labels,
            orientation="h",
            marker_color=colors,
            hovertemplate="%{y}: covered in %{x} document(s)<extra></extra>"
        ))
        fig.update_layout(
            title="Chronic Conditions Covered Across Corpus",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis=dict(title="Number of Documents", dtick=1)
        )
        return fig

    # Chart 3: Outcome domains covered
    def build_outcomes_chart():
        domain_counts = Counter()
        domain_tiers = {}

        for doc in DOCUMENTS:
            for domain in doc["outcome_domains"]:
                domain_counts[domain] += 1
                if domain not in domain_tiers:
                    domain_tiers[domain] = doc["evidence_tier"]
                else:
                    domain_tiers[domain] = min(
                        domain_tiers[domain], doc["evidence_tier"])

        domains = sorted(domain_counts.keys(),
                        key=lambda x: domain_counts[x], reverse=True)
        counts = [domain_counts[d] for d in domains]
        labels = [OUTCOME_DOMAIN_LABELS.get(d, d) for d in domains]
        colors = [TIER_COLORS[domain_tiers[d]] for d in domains]

        fig = go.Figure(go.Bar(
            x=counts,
            y=labels,
            orientation="h",
            marker_color=colors,
            hovertemplate="%{y}: %{x} document(s)<extra></extra>"
        ))
        fig.update_layout(
            title="Outcome Domains Covered Across Corpus",
            height=400,
            margin=dict(l=20, r=20, t=40, b=20),
            xaxis=dict(title="Number of Documents", dtick=1)
        )
        return fig

    
    # Render charts in 2x2 grid
    row1_col1, row1_col2 = st.columns(2)
    row2_col1, row2_col2 = st.columns(2)

    with row1_col1:
        st.plotly_chart(build_tier_donut(), use_container_width=True)

    with row1_col2:
        st.plotly_chart(build_program_type_chart(), use_container_width=True)

    with row2_col1:
        st.plotly_chart(build_population_chart(), use_container_width=True)

    with row2_col2:
        st.plotly_chart(build_outcomes_chart(), use_container_width=True)

    # Corpus summary table
    st.divider()
    st.markdown("### Corpus Document Summary")
    table_data = []
    for d in DOCUMENTS:
        table_data.append({
            "Document": f"{d['authors']} ({d['year']})",
            "Evidence Tier": TIER_LABELS[d["evidence_tier"]],
            "Program Type": d["program_type"],
            "Sample Size": f"{d['sample_size']:,}" if d["sample_size"] else "N/A",
            "Geography": ", ".join(d["geography"])
        })
    st.dataframe(pd.DataFrame(table_data), use_container_width=True,
                hide_index=True)

# ── TAB 3: DOCUMENT EXCERPTS ─────────────────────────────────────────────────
with tab3:
    st.markdown("### Supporting Document Excerpts")

    if "last_chunks" not in st.session_state:
        st.info(
            "Run a query in the Query & Analysis tab first. "
            "The excerpts retrieved for your last query will appear here."
        )
    else:
        chunks = st.session_state.last_chunks
        st.caption(
            f"{len(chunks)} excerpts retrieved for your last query, "
            "ranked by relevance."
        )

        for i, (chunk, score) in enumerate(chunks):
            meta = chunk.metadata
            tier = next(
                (d["evidence_tier"] for d in DOCUMENTS
                 if d["doc_id"] == meta.get("doc_id")), None
            )
            tier_label = TIER_LABELS.get(tier, "Unknown") if tier else "Unknown"
            tier_color = TIER_COLORS.get(tier, "#888888") if tier else "#888888"

            with st.expander(
                f"Excerpt {i+1}: {meta.get('authors', 'Unknown')} "
                f"({meta.get('year', 'N/A')}) | "
                f"Relevance: {score:.3f} | {tier_label}"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**Title:** {meta.get('title', 'N/A')}")
                    st.markdown(f"**Authors:** {meta.get('authors', 'N/A')}")
                    st.markdown(f"**Year:** {meta.get('year', 'N/A')}")
                    st.markdown(f"**Evidence Tier:** {tier_label}")
                with col2:
                    st.markdown(
                        f"**Program:** {meta.get('program_type', 'N/A')}")
                    st.markdown(
                        f"**Population:** {meta.get('population', 'N/A')}")
                    st.markdown(
                        f"**Geography:** {meta.get('geography', 'N/A')}")
                    st.markdown(
                        f"**Relevance Score:** {score:.3f}")
                st.divider()
                st.markdown("**Excerpt:**")
                st.text(chunk.page_content)