"""
GO StudentOS Deterministic GitHub Portfolio & Repository Relevance Engine
Pure, deterministic unit-tested functions. Zero LLM guessing.
"""

from typing import Dict, List, Any


def compute_repository_relevance(
    repo_data: Dict[str, Any],
    target_skills: List[str] = None,
) -> Dict[str, Any]:
    """
    Computes a deterministic 0-100 relevance score for a GitHub repository.
    Rubric breakdown:
    - Documentation (README & description): Max 25 points
    - Target Skill Alignment (Language & topics match): Max 40 points
    - Engineering Rigour (Tests, commits, community signals): Max 35 points
    """
    if target_skills is None:
        target_skills = []
    
    target_skills_clean = [s.strip().lower() for s in target_skills if s]

    # 1. Documentation & Clarity (Max 25)
    readme_score = 0
    if repo_data.get("has_readme", False):
        readme_score += 15
    desc = repo_data.get("description") or ""
    if len(desc.strip()) >= 30:
        readme_score += 10
    elif len(desc.strip()) > 0:
        readme_score += 5
    readme_score = min(25, readme_score)

    # 2. Skill Alignment (Max 40)
    skill_score = 0
    matched_skills = set()
    repo_lang = (repo_data.get("language") or "").strip().lower()
    repo_topics = [str(t).strip().lower() for t in repo_data.get("topics", [])]
    
    # Combined search space for the repository
    repo_tags = set(repo_topics)
    if repo_lang:
        repo_tags.add(repo_lang)
    
    for skill in target_skills_clean:
        if skill in repo_tags or any(skill in tag for tag in repo_tags) or (skill in desc.lower()):
            matched_skills.add(skill)

    if target_skills_clean:
        # Match density: 20 pts per matching skill up to 40 max
        skill_score = min(40, len(matched_skills) * 20)
    else:
        # Neutral baseline if no target skills set: 15 pts if standard language present
        skill_score = 15 if repo_lang else 0

    # 3. Engineering Rigour (Max 35)
    rigour_score = 0
    if repo_data.get("has_tests", False):
        rigour_score += 15
    
    commits = repo_data.get("commit_count", 0)
    if commits >= 10:
        rigour_score += 10
    elif commits >= 3:
        rigour_score += 5
    
    stars = repo_data.get("stars_count", 0)
    forks = repo_data.get("forks_count", 0)
    if stars + forks >= 5:
        rigour_score += 10
    elif stars + forks >= 1:
        rigour_score += 5

    rigour_score = min(35, rigour_score)

    total_score = min(100, readme_score + skill_score + rigour_score)

    return {
        "role_relevance_score": float(total_score),
        "score_breakdown": {
            "readme_score": readme_score,
            "skill_alignment_score": skill_score,
            "engineering_rigour_score": rigour_score,
            "matched_skills": sorted(list(matched_skills)),
        },
    }


def compute_overall_github_score(repositories: List[Dict[str, Any]]) -> float:
    """
    Computes overall GitHub portfolio score from a list of repositories.
    Featured repos are weighted double. Returns float 0.0 to 100.0.
    """
    if not repositories:
        return 0.0

    total_weight = 0
    weighted_sum = 0.0

    for repo in repositories:
        score = float(repo.get("role_relevance_score", 0.0))
        weight = 2 if repo.get("is_featured", False) else 1
        weighted_sum += score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0

    return round(weighted_sum / total_weight, 2)


def generate_project_recommendations(
    target_role_title: str,
    actionable_gaps: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Generates deterministic project build recommendations directly mapped
    to unclosed skill gaps for the student's target career role.
    """
    recommendations = []
    
    gap_names = [g.get("skill_name", "") for g in actionable_gaps[:3]]
    
    if not gap_names:
        # Default capstone recommendation for the role
        recommendations.append({
            "title": f"Production-Grade {target_role_title} Showcase Application",
            "tagline": "End-to-end full stack deployment with CI/CD, unit tests, and metrics.",
            "target_gap": "Full Portfolio Completeness",
            "suggested_stack": ["Python", "Docker", "PostgreSQL", "GitHub Actions"],
            "difficulty": "advanced",
            "key_deliverables": [
                "Implement structured logging, health checks, and OpenAPI documentation.",
                "Set up GitHub Actions automated test workflow with >80% coverage.",
                "Include comprehensive architecture diagrams in the README.",
            ],
        })
        return recommendations

    for gap in actionable_gaps[:3]:
        skill_name = gap.get("skill_name", "Core Tech")
        skill_slug = gap.get("skill_slug", "")
        
        if skill_slug in ["postgresql", "sql", "database"]:
            recommendations.append({
                "title": "High-Throughput Timeseries Metric Aggregator",
                "tagline": "Real-time metrics store utilizing indexed PostgreSQL with partitioned tables.",
                "target_gap": skill_name,
                "suggested_stack": ["PostgreSQL", "Python/Go", "Docker", "TimescaleDB"],
                "difficulty": "intermediate",
                "key_deliverables": [
                    "Design normalized schema with composite B-Tree indexes.",
                    "Benchmark query execution time using EXPLAIN ANALYZE.",
                    "Write migration scripts and connection pooling with pgBouncer.",
                ],
            })
        elif skill_slug in ["docker", "devops", "kubernetes", "ci-cd"]:
            recommendations.append({
                "title": "Multi-Stage Containerized Microservice Pipeline",
                "tagline": "Self-healing microservice with multi-stage Docker build and GitHub Actions.",
                "target_gap": skill_name,
                "suggested_stack": ["Docker", "GitHub Actions", "FastAPI/Go", "Prometheus"],
                "difficulty": "intermediate",
                "key_deliverables": [
                    "Optimize Dockerfile with multi-stage builds to minimize image size (<50MB).",
                    "Automate linting, unit testing, and Docker image publishing via GitHub Actions.",
                    "Include Docker Compose setup with healthchecks and restart policies.",
                ],
            })
        elif skill_slug in ["redis", "caching", "system-design"]:
            recommendations.append({
                "title": "Distributed Rate Limiter & Token Bucket Service",
                "tagline": "High-concurrency sliding window rate limiter backed by Redis cluster.",
                "target_gap": skill_name,
                "suggested_stack": ["Redis", "Python/NodeJS", "Docker", "k6 Load Testing"],
                "difficulty": "intermediate",
                "key_deliverables": [
                    "Implement atomic Lua script for sliding log rate limiting.",
                    "Benchmarked with k6 load testing under 1,000 req/sec without race conditions.",
                    "Add automated integration tests verifying HTTP 429 throttling.",
                ],
            })
        else:
            recommendations.append({
                "title": f"Production Service Demonstrating {skill_name}",
                "tagline": f"Hands-on portfolio repository explicitly closing your {skill_name} gap.",
                "target_gap": skill_name,
                "suggested_stack": [skill_name, "Git", "GitHub Actions", "Pytest/Jest"],
                "difficulty": "intermediate",
                "key_deliverables": [
                    f"Core application logic implementing {skill_name} design patterns.",
                    "Unit test suite proving edge-case error handling.",
                    "Comprehensive README detailing problem context and local reproduction instructions.",
                ],
            })

    return recommendations
