"""
GO StudentOS Pure Readiness Engine
Zero ORM imports.
Honesty rule: unmeasured components score 50.0 (neutral prior) with status: "insufficient_data".
Strongest/weakest rank by the component's own 0-100 score.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from apps.scoring.weights import (
    COMPONENT_WEIGHTS,
    INSUFFICIENT_DATA_PRIOR,
    WEIGHTS_VERSION,
)


@dataclass(frozen=True)
class ComponentInput:
    key: str
    has_data: bool
    score: Optional[float] = None
    detail: Optional[dict] = None


def compute_readiness(inputs: List[ComponentInput]) -> dict:
    input_map: Dict[str, ComponentInput] = {c.key: c for c in inputs}

    components = {}
    weighted_total = 0.0
    measured_components = []
    insufficient_components = []

    for comp_key, weight in COMPONENT_WEIGHTS.items():
        inp = input_map.get(comp_key)

        if inp and inp.has_data and inp.score is not None:
            raw_score = round(max(0.0, min(100.0, float(inp.score))), 1)
            status = "measured"
            is_measured = True
            detail = inp.detail or {}
            measured_components.append((comp_key, raw_score, weight))
        else:
            raw_score = INSUFFICIENT_DATA_PRIOR  # Neutral honest prior: 50.0
            status = "insufficient_data"
            is_measured = False
            detail = {"reason": "No evidence or inputs recorded yet."}
            insufficient_components.append(comp_key)

        weighted_contribution = round(raw_score * (weight / 100.0), 2)
        weighted_total += weighted_contribution

        components[comp_key] = {
            "score": int(raw_score) if raw_score.is_integer() else raw_score,
            "weight": weight,
            "weighted_contribution": weighted_contribution,
            "status": status,
            "is_measured": is_measured,
            "detail": detail,
        }

    overall_score = int(round(weighted_total))

    # Determine confidence level based on number of measured components
    measured_count = len(measured_components)
    if measured_count == 0:
        confidence = "none"
        explanation = (
            f"Overall readiness is currently at the neutral baseline of {overall_score}/100 "
            "because no components have been evaluated yet. Add skills and project work to personalize your score."
        )
    elif measured_count <= 2:
        confidence = "low"
        explanation = (
            f"Readiness score of {overall_score}/100 is based on {measured_count} of 8 components. "
            "Unmeasured components use a neutral 50/100 baseline."
        )
    elif measured_count <= 5:
        confidence = "medium"
        explanation = (
            f"Readiness score of {overall_score}/100 reflects {measured_count} evaluated components."
        )
    else:
        confidence = "high"
        explanation = (
            f"High-confidence readiness score of {overall_score}/100 across {measured_count} evaluated components."
        )

    # Section E Bug 11: Rank strongest/weakest by component's OWN score (not weighted contribution!)
    if measured_count >= 2:
        # Sort measured by component score
        sorted_by_score = sorted(measured_components, key=lambda x: x[1])
        weakest_key, weakest_score, _ = sorted_by_score[0]
        strongest_key, strongest_score, _ = sorted_by_score[-1]
        strongest = {"key": strongest_key, "score": strongest_score}
        weakest = {"key": weakest_key, "score": weakest_score}
    elif measured_count == 1:
        comp_key, score, _ = measured_components[0]
        strongest = {"key": comp_key, "score": score}
        weakest = None
    else:
        strongest = None
        weakest = None

    # Biggest gain opportunity: score distance * weight
    opportunity = []
    for comp_key, weight in COMPONENT_WEIGHTS.items():
        comp_score = components[comp_key]["score"]
        gain_potential = (100.0 - float(comp_score)) * (weight / 100.0)
        opportunity.append((comp_key, gain_potential))
    opportunity.sort(key=lambda x: -x[1])
    biggest_gain = {
        "key": opportunity[0][0],
        "potential_gain_points": round(opportunity[0][1], 1),
    }

    return {
        "score": overall_score,
        "overall_score": overall_score,
        "weights_version": WEIGHTS_VERSION,
        "confidence": confidence,
        "explanation": explanation,
        "disclaimer": "Readiness is an indicative signal based on provided evidence, never an employment guarantee.",
        "components": components,
        "strongest": strongest,
        "weakest": weakest,
        "biggest_gain": biggest_gain,
        "insufficient_components": insufficient_components,
        "drivers": {
            "strongest": strongest,
            "weakest": weakest,
            "biggest_gain": biggest_gain,
            "measured_count": measured_count,
            "insufficient_components": insufficient_components,
        },
    }
