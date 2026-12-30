"""
GO StudentOS Pure Scoring Configuration & Weights
Architecture constraint: ZERO imports from Django or the database.
"""

WEIGHTS_VERSION = "2026.11.v1"

INSUFFICIENT_DATA_PRIOR = 50.0

PROVENANCE_CONFIDENCE = {
    "self": 0.85,          # Self-reported claim discounted to 85%
    "project": 0.90,       # Project evidence
    "certificate": 0.95,   # Validated external certificate
    "github": 0.95,        # Code analysis
    "quiz": 1.0,           # Demonstrated quiz/test ability counts at 100%
}

COMPONENT_WEIGHTS = {
    "technical_skills": 25,
    "projects": 15,
    "dsa": 10,
    "resume": 10,
    "github": 10,
    "interview": 10,
    "communication": 10,
    "experience": 10,
}

# Non-negotiable check: weights must sum to exactly 100
assert sum(COMPONENT_WEIGHTS.values()) == 100, f"Weights must sum to 100, got {sum(COMPONENT_WEIGHTS.values())}"
