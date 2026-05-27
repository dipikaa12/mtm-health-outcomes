# Corpus metadata configuration
# Update this file when documents are added or changed
# All chart data in streamlit_app.py derives from these definitions

DOCUMENTS = [
    {
        "doc_id": "DOC001",
        "title": "MTM and Nutrition Therapy in CHF Patients",
        "authors": "Belak et al.",
        "year": 2022,
        "source_type": "peer_reviewed_study",
        "evidence_tier": 1,
        "evidence_strength": "strong",
        "program_type": "MTM",
        "population": ["heart_failure"],
        "outcome_domains": ["hospitalization", "biometric", "diet_quality"],
        "geography": ["Massachusetts"],
        "sample_size": 39
    },
    {
        "doc_id": "DOC002",
        "title": "Association Between MTM Program Receipt and Health Care Use",
        "authors": "Berkowitz et al.",
        "year": 2019,
        "source_type": "peer_reviewed_study",
        "evidence_tier": 1,
        "evidence_strength": "strong",
        "program_type": "MTM",
        "population": ["heart_failure", "diabetes", "HIV", "cancer"],
        "outcome_domains": ["hospitalization", "cost", "SNF_admissions"],
        "geography": ["Massachusetts"],
        "sample_size": 1020
    },
    {
        "doc_id": "DOC003",
        "title": "Implementation Considerations for Medically Tailored Meals",
        "authors": "FIMC/Tufts",
        "year": 2024,
        "source_type": "policy_synthesis",
        "evidence_tier": 2,
        "evidence_strength": "moderate",
        "program_type": "MTM",
        "population": ["general"],
        "outcome_domains": ["hospitalization", "cost", "implementation"],
        "geography": ["national"],
        "sample_size": None
    },
    {
        "doc_id": "DOC004",
        "title": "National Expansion of MTM Coverage and Health Expenditures",
        "authors": "Hager et al.",
        "year": 2022,
        "source_type": "modeling_study",
        "evidence_tier": 2,
        "evidence_strength": "moderate",
        "program_type": "MTM",
        "population": ["general", "diabetes", "heart_failure"],
        "outcome_domains": ["hospitalization", "cost", "cost_effectiveness"],
        "geography": ["national"],
        "sample_size": 6309998
    },
    {
        "doc_id": "DOC005",
        "title": "The Impact of Poverty, Food Insecurity, and Poor Nutrition on Health",
        "authors": "FRAC",
        "year": 2023,
        "source_type": "advocacy_org",
        "evidence_tier": 3,
        "evidence_strength": "weak_to_moderate",
        "program_type": "food_insecurity_general",
        "population": ["general"],
        "outcome_domains": ["SDOH", "nutrition", "chronic_disease"],
        "geography": ["national"],
        "sample_size": None
    },
    {
        "doc_id": "DOC006",
        "title": "Impact of Produce Prescriptions on Cardiometabolic Health Outcomes",
        "authors": "Hager et al.",
        "year": 2023,
        "source_type": "peer_reviewed_study",
        "evidence_tier": 1,
        "evidence_strength": "moderate",
        "program_type": "produce_prescription",
        "population": ["general", "diabetes", "cardiometabolic_risk"],
        "outcome_domains": ["cardiometabolic_risk", "food_security",
                           "diet_quality", "HbA1c"],
        "geography": ["national"],
        "sample_size": 3881
    }
]

# Derived lookups used by charts
TIER_LABELS = {
    1: "Tier 1: Peer-Reviewed Clinical",
    2: "Tier 2: Modeled or Synthesized",
    3: "Tier 3: Contextual & Background"
}

TIER_COLORS = {
    1: "#2ecc71",
    2: "#f39c12",
    3: "#3498db"
}

OUTCOME_DOMAIN_LABELS = {
    "hospitalization": "Hospitalization",
    "cost": "Cost / Savings",
    "cost_effectiveness": "Cost Effectiveness",
    "SNF_admissions": "SNF Admissions",
    "biometric": "Biometric Outcomes",
    "diet_quality": "Diet Quality",
    "food_security": "Food Security",
    "SDOH": "SDOH",
    "nutrition": "Nutrition",
    "chronic_disease": "Chronic Disease",
    "cardiometabolic_risk": "Cardiometabolic Risk",
    "HbA1c": "HbA1c / Glycemic Control",
    "implementation": "Implementation"
}

POPULATION_LABELS = {
    "heart_failure": "Heart Failure",
    "diabetes": "Diabetes",
    "HIV": "HIV",
    "cancer": "Cancer",
    "cardiometabolic_risk": "Cardiometabolic Risk",
    "general": "General Population"
}