"""
GO StudentOS Input-Analyzing Interview & Mentor Response Engine
Pure Python input analysis — inspects the candidate's/student's actual words,
technical/behavioral concepts, trade-offs, structure, and gaps without predefined
canned chat replies or external LLM fabrication.
"""

import re
from typing import Dict, List, Optional, Tuple


CONCEPT_CATEGORIES: Dict[str, Dict[str, object]] = {
    "caching_latency": {
        "label": "Caching & Latency Optimization",
        "keywords": [
            "redis", "memcached", "cache", "caching", "ttl", "invalidation",
            "eviction", "lru", "cdn", "read-through", "write-through", "latency", "p99",
        ],
        "probe": "How would you handle cache invalidation on writes or prevent a cache stampede when keys expire?",
    },
    "data_storage": {
        "label": "Database Design & Query Efficiency",
        "keywords": [
            "postgres", "postgresql", "mysql", "sqlite", "sql", "nosql", "mongodb",
            "index", "indexing", "b-tree", "join", "select_related", "prefetch_related",
            "n+1", "acid", "normalization", "denormalization", "sharding", "partition", "schema",
        ],
        "probe": "What indexing strategy or schema/query optimization would keep reads fast as table size grows 10x?",
    },
    "concurrency_consistency": {
        "label": "Concurrency, Locking & Consistency",
        "keywords": [
            "concurrency", "concurrent", "race condition", "lock", "locking",
            "optimistic", "pessimistic", "transaction", "isolation", "idempotency",
            "idempotent", "deadlock", "mutex", "semaphore", "thread", "async",
            "asyncio", "coroutine", "atomic", "select_for_update",
        ],
        "probe": "If two concurrent requests update the same resource simultaneously, how would you guarantee consistency without causing deadlocks?",
    },
    "scale_reliability": {
        "label": "Scalability, Async Processing & Reliability",
        "keywords": [
            "load balancer", "horizontal scaling", "stateless", "rate limit",
            "circuit breaker", "retry", "backoff", "queue", "celery", "kafka",
            "rabbitmq", "worker", "replica", "failover", "monitoring", "logging",
            "metrics", "health check", "timeout", "throughput", "backpressure", "availability",
        ],
        "probe": "What failure modes could break this pipeline under traffic spikes (e.g., downstream timeouts or replica lag), and how would you degrade gracefully?",
    },
    "api_security": {
        "label": "API Contracts, Auth & Security",
        "keywords": [
            "rest", "graphql", "http", "status code", "pagination", "cursor",
            "jwt", "oauth", "session", "cookie", "csrf", "cors", "validation",
            "sanitization", "rbac", "authorization", "authentication", "encryption",
        ],
        "probe": "How would you enforce authentication, input validation, and authorization checks at the API boundary?",
    },
    "frontend_ui": {
        "label": "Frontend Rendering, State & Accessibility",
        "keywords": [
            "react", "next", "nextjs", "dom", "virtual dom", "hydration", "ssr",
            "csr", "state", "memoization", "useeffect", "debouncing", "throttling",
            "accessibility", "aria", "wcag", "cls", "lcp", "bundle", "code splitting",
        ],
        "probe": "How would this frontend design impact bundle size, unnecessary re-renders, and keyboard/screen-reader accessibility?",
    },
    "dsa_algorithms": {
        "label": "Algorithm & Data Structure Selection",
        "keywords": [
            "hash", "hashmap", "hash map", "dict", "dictionary", "set", "array",
            "two pointer", "two pointers", "sliding window", "binary search",
            "heap", "priority queue", "min heap", "max heap", "stack", "queue",
            "tree", "bst", "trie", "graph", "bfs", "dfs", "topological",
            "dynamic programming", "dp", "greedy", "backtracking", "recursion",
            "memoization", "sort", "sorting", "prefix sum", "linked list",
        ],
        "probe": "Which data structure makes your core lookup or update operation optimal, and why is it better than a brute-force scan?",
    },
    "dsa_complexity_edges": {
        "label": "Complexity Analysis & Edge Cases",
        "keywords": [
            "o(1)", "o(n)", "o(log n)", "o(n log n)", "o(n^2)", "o(k)",
            "time complexity", "space complexity", "complexity", "memory",
            "edge case", "empty", "null", "duplicate", "duplicates", "negative",
            "overflow", "sorted", "invariant",
        ],
        "probe": "What are the exact worst-case time and space complexities, and which edge cases (empty input, duplicates, single element) could break your logic?",
    },
}

TRADEOFF_MARKERS = [
    "trade-off", "tradeoff", "trade off", "pros", "cons", "versus", " vs ",
    "instead of", "however", "whereas", "although", "compared to", "downside",
    "overhead", "because", "at the cost of", "alternatively",
]

UNCERTAINTY_PATTERNS = [
    r"\bi\s+(?:don'?t|do\s+not)\s+know\b",
    r"\bno\s+idea\b",
    r"\bnot\s+sure\b",
    r"\bi'?m\s+unsure\b",
    r"\bcan'?t\s+remember\b",
    r"\bskip\b",
    r"\bpass\b",
    r"^\s*(?:idk|na|n/a|\?+|none|nothing|test|asdf|hello|hi)\s*$",
]

STAR_SIGNALS = {
    "situation_task": {
        "label": "Situation / Task Context",
        "keywords": [
            "project", "team", "sprint", "deadline", "production", "outage",
            "bug", "bottleneck", "conflict", "requirement", "assigned", "tasked",
            "goal", "problem", "issue", "when", "during",
        ],
        "probe": "Set clearer context: what was the specific project constraint, team situation, or goal at stake?",
    },
    "action": {
        "label": "Personal Ownership & Action",
        "keywords": [
            "i designed", "i built", "i implemented", "i debugged", "i profiled",
            "i refactored", "i investigated", "i proposed", "i collaborated",
            "i resolved", "i wrote", "i created", "i tested", "i led", "decided",
            "diagnosed", "isolated", "communicated",
        ],
        "probe": "Focus on YOUR direct actions rather than generalities: what exact steps did you personally take to diagnose and solve it?",
    },
    "result": {
        "label": "Measurable Result & Reflection",
        "keywords": [
            "reduced", "improved", "increased", "decreased", "resolved", "shipped",
            "delivered", "saved", "eliminated", "prevented", "faster", "latency",
            "error rate", "learned", "takeaway", "outcome", "result",
        ],
        "probe": "Quantify the final outcome: what measurable impact (time saved, latency drop, bug resolution) came out of it, and what did you learn?",
    },
}

TYPE_DIMENSIONS: Dict[str, List[str]] = {
    "technical": [
        "data_storage",
        "caching_latency",
        "concurrency_consistency",
        "scale_reliability",
        "api_security",
    ],
    "system_design": [
        "data_storage",
        "caching_latency",
        "scale_reliability",
        "concurrency_consistency",
        "api_security",
    ],
    "dsa": [
        "dsa_algorithms",
        "dsa_complexity_edges",
    ],
    "behavioral": [
        "situation_task",
        "action",
        "result",
    ],
}


def _extract_meaningful_words(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9_+#.-]+", text.lower())


def _is_non_answer_or_uncertain(text: str, words: List[str]) -> Tuple[bool, Optional[str]]:
    lower = text.strip().lower()
    for pat in UNCERTAINTY_PATTERNS:
        if re.search(pat, lower):
            return True, "uncertain_or_skip"
    if len(words) < 6:
        return True, "too_brief"
    unique_ratio = len(set(words)) / max(1, len(words))
    if len(words) >= 6 and unique_ratio < 0.35:
        return True, "repetitive_input"
    return False, None


def _match_keywords(text_lower: str, keywords: List[str]) -> List[str]:
    matched = []
    for kw in keywords:
        if len(kw) <= 3 and kw.isalpha():
            if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                matched.append(kw)
        elif kw in text_lower:
            matched.append(kw)
    return matched


def _infer_active_topic_dimensions(prompt_text: str, interview_type: str) -> List[str]:
    """Identify which dimensions the interviewer's last prompt specifically asked about."""
    prompt_lower = (prompt_text or "").lower()
    defaults = TYPE_DIMENSIONS.get(interview_type, TYPE_DIMENSIONS["technical"])
    matched_dims = []
    for dim in defaults:
        kws = (
            STAR_SIGNALS[dim]["keywords"]
            if interview_type == "behavioral"
            else CONCEPT_CATEGORIES[dim]["keywords"]
        )
        if _match_keywords(prompt_lower, kws):
            matched_dims.append(dim)
    return matched_dims or defaults[:2]


def analyze_candidate_answer(
    answer_text: str,
    interview_type: str = "technical",
    role_skill_names: Optional[List[str]] = None,
    last_prompt: str = "",
) -> dict:
    """
    Analyze a single candidate answer string across domain concepts, role skills,
    trade-off reasoning, STAR structure, clarity/conciseness, and missing elements.
    """
    text = (answer_text or "").strip()
    words = _extract_meaningful_words(text)
    word_count = len(words)
    lower = text.lower()
    is_non_answer, non_answer_reason = _is_non_answer_or_uncertain(text, words)

    detected_keywords: List[str] = []
    covered_dimensions: List[str] = []

    if interview_type == "behavioral":
        for dim_key, cfg in STAR_SIGNALS.items():
            hits = _match_keywords(lower, cfg["keywords"])
            if hits:
                covered_dimensions.append(dim_key)
                detected_keywords.extend(hits[:3])
    else:
        search_pool = (
            ["dsa_algorithms", "dsa_complexity_edges", "data_storage"]
            if interview_type == "dsa"
            else list(CONCEPT_CATEGORIES.keys())
        )
        for dim_key in search_pool:
            hits = _match_keywords(lower, CONCEPT_CATEGORIES[dim_key]["keywords"])
            if hits:
                covered_dimensions.append(dim_key)
                detected_keywords.extend(hits[:4])

    # Check target role skills mentioned specifically by name
    matched_role_skills: List[str] = []
    for sk in role_skill_names or []:
        sk_lower = sk.lower().strip()
        if sk_lower and re.search(rf"\b{re.escape(sk_lower)}\b", lower):
            matched_role_skills.append(sk)
            if sk_lower not in detected_keywords:
                detected_keywords.append(sk)

    has_tradeoffs = any(m in lower for m in TRADEOFF_MARKERS)
    has_metrics = bool(
        re.search(r"\b\d+(?:\.\d+)?\s*(?:ms|s|%|x|k|mb|gb|rps|qps|req|users?|records?)\b", lower)
    )
    sentence_count = max(1, len([s for s in re.split(r"[.!?]+", text) if s.strip()]))

    expected_dims = _infer_active_topic_dimensions(last_prompt, interview_type)
    missing_dims = [d for d in expected_dims if d not in covered_dimensions]
    if not missing_dims:
        all_dims = TYPE_DIMENSIONS.get(interview_type, TYPE_DIMENSIONS["technical"])
        missing_dims = [d for d in all_dims if d not in covered_dimensions]

    # Deduplicate keywords while preserving order
    unique_keywords = list(dict.fromkeys(detected_keywords))

    if is_non_answer or (len(unique_keywords) == 0 and word_count < 12):
        quality = "needs_detail"
    elif (
        len(unique_keywords) >= 3
        and word_count >= 25
        and (has_tradeoffs or has_metrics or len(covered_dimensions) >= 2)
    ):
        quality = "strong"
    else:
        quality = "partial"

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "is_non_answer": is_non_answer,
        "non_answer_reason": non_answer_reason,
        "detected_concepts": unique_keywords,
        "matched_role_skills": matched_role_skills,
        "covered_dimensions": covered_dimensions,
        "missing_dimensions": missing_dims,
        "has_tradeoffs": has_tradeoffs,
        "has_metrics": has_metrics,
        "quality": quality,
    }


def _dimension_label(dim_key: str, interview_type: str) -> str:
    if interview_type == "behavioral":
        return STAR_SIGNALS.get(dim_key, {}).get("label", dim_key)
    return CONCEPT_CATEGORIES.get(dim_key, {}).get("label", dim_key)


def _dimension_probe(dim_key: str, interview_type: str) -> str:
    if interview_type == "behavioral":
        return STAR_SIGNALS.get(dim_key, {}).get("probe", "Give a concrete example from your experience.")
    return CONCEPT_CATEGORIES.get(dim_key, {}).get("probe", "Explain the underlying trade-offs.")


def generate_dynamic_followup(
    *,
    user_content: str,
    interview_type: str,
    role_name: str,
    role_skill_names: Optional[List[str]] = None,
    transcript_messages: Optional[List[dict]] = None,
) -> dict:
    """
    Analyze candidate's input directly and synthesize a non-generic follow-up response
    addressing what they actually wrote, what is missing, and which unasked angle comes next.
    """
    history = transcript_messages or []
    last_interviewer_prompt = ""
    for msg in reversed(history):
        if msg.get("role") == "interviewer":
            last_interviewer_prompt = msg.get("content", "")
            break

    current_analysis = analyze_candidate_answer(
        user_content,
        interview_type=interview_type,
        role_skill_names=role_skill_names,
        last_prompt=last_interviewer_prompt,
    )

    # Aggregate dimensions covered across all candidate replies so far (including current)
    already_covered = set(current_analysis["covered_dimensions"])
    substantive_turns = 1 if not current_analysis["is_non_answer"] and current_analysis["word_count"] >= 15 else 0
    for msg in history:
        if msg.get("role") == "candidate":
            prev = analyze_candidate_answer(
                msg.get("content", ""),
                interview_type=interview_type,
                role_skill_names=role_skill_names,
            )
            already_covered.update(prev["covered_dimensions"])
            if not prev["is_non_answer"] and prev["word_count"] >= 15:
                substantive_turns += 1

    detected = current_analysis["detected_concepts"]
    all_dims = TYPE_DIMENSIONS.get(interview_type, TYPE_DIMENSIONS["technical"])
    uncovered_global = [d for d in all_dims if d not in already_covered]
    missing_here = current_analysis["missing_dimensions"]
    next_dim = (
        missing_here[0]
        if missing_here
        else (uncovered_global[0] if uncovered_global else None)
    )

    # Build grounded, input-specific interviewer reply
    excerpt = " ".join(user_content.strip().split()[:14])
    if len(user_content.strip().split()) > 14:
        excerpt += "..."

    if current_analysis["is_non_answer"]:
        if current_analysis["non_answer_reason"] == "uncertain_or_skip":
            opening = (
                f"You noted you're unsure here (\"{excerpt}\"). "
                f"In a real {role_name} interview, break the problem down from first principles rather than stopping."
            )
        else:
            opening = (
                f"Your response (\"{excerpt}\", {current_analysis['word_count']} words) is too brief to assess "
                f"your reasoning for {role_name}."
            )
        hint_dim = next_dim or all_dims[0]
        hint_label = _dimension_label(hint_dim, interview_type)
        reply = (
            f"{opening} Focus specifically on {hint_label}: "
            f"{_dimension_probe(hint_dim, interview_type)}"
        )
    else:
        if detected:
            cited_str = ", ".join(detected[:4])
            ack = f"In your answer, you referenced {cited_str}."
        else:
            ack = (
                f"I reviewed your {current_analysis['word_count']}-word explanation (\"{excerpt}\"), "
                f"though I didn't detect specific technical or structural terminology yet."
            )

        gaps_notes: List[str] = []
        if interview_type == "behavioral":
            if not current_analysis["has_metrics"]:
                gaps_notes.append("quantified results or impact")
            if "action" not in current_analysis["covered_dimensions"]:
                gaps_notes.append("the specific actions you personally took")
        else:
            if not current_analysis["has_tradeoffs"]:
                gaps_notes.append("explicit trade-offs (pros vs. cons compared to an alternative)")
            if interview_type == "dsa" and "dsa_complexity_edges" not in current_analysis["covered_dimensions"]:
                gaps_notes.append("Big-O time/space complexity and edge cases")

        if substantive_turns >= 3 and not uncovered_global and current_analysis["quality"] == "strong":
            covered_labels = ", ".join(_dimension_label(d, interview_type) for d in all_dims if d in already_covered)
            gap_reminder = (
                f" Consider adding {gaps_notes[0]} to make your final transcript stronger."
                if gaps_notes
                else ""
            )
            reply = (
                f"{ack} Across your responses, you have addressed {covered_labels}.{gap_reminder} "
                f"You can click \"Finish & Evaluate\" whenever you are ready for your rubric score, "
                f"or keep practicing by explaining how you'd handle a major edge case."
            )
        else:
            gap_clause = f" You haven't yet explained {' or '.join(gaps_notes)}." if gaps_notes else ""
            probe_dim = next_dim or all_dims[-1]
            # Anchor follow-up directly to what they mentioned when relevant
            if detected and probe_dim in ("caching_latency", "data_storage", "dsa_complexity_edges"):
                probe_q = f"Building on {detected[0]}: {_dimension_probe(probe_dim, interview_type)}"
            else:
                probe_q = _dimension_probe(probe_dim, interview_type)
            reply = f"{ack}{gap_clause} Next: {probe_q}"

    covered_labels = [_dimension_label(d, interview_type) for d in current_analysis["covered_dimensions"]]
    missing_labels = [_dimension_label(d, interview_type) for d in missing_here[:2]]

    return {
        "reply": reply,
        "analysis": {
            "quality": current_analysis["quality"],
            "word_count": current_analysis["word_count"],
            "detected_concepts": detected[:8],
            "has_tradeoffs": current_analysis["has_tradeoffs"],
            "has_metrics": current_analysis["has_metrics"],
            "covered_aspects": covered_labels,
            "missing_aspects": missing_labels,
        },
    }


def build_initial_interview_prompt(
    interview_type: str,
    role_name: str,
    role_skills: Optional[List[str]] = None,
) -> str:
    """Create a role-tailored opening prompt aligned with the session type and target role."""
    top_skills = ", ".join((role_skills or [])[:3])
    skill_context = f" using {top_skills}" if top_skills else ""

    if interview_type == "dsa":
        return (
            f"Welcome to your DSA interview for {role_name}. "
            "Suppose your service receives a stream of API latency values and needs the top K slowest requests, "
            "or must detect duplicate request IDs within a sliding window of T seconds. "
            "Walk through your choice of data structure, algorithm, edge cases, and Big-O time/space complexity."
        )
    if interview_type == "system_design":
        return (
            f"Welcome to your System Design session for {role_name}{skill_context}. "
            "Design a notification or job-status service handling 10,000 requests/min with strict latency SLAs. "
            "Explain your data storage model, caching strategy, asynchronous bottlenecks, and failure trade-offs."
        )
    if interview_type == "behavioral":
        return (
            f"Welcome to your behavioral & communication round for {role_name}. "
            "Tell me about a time you faced an unexpected technical bug, conflicting requirement, or tight deadline. "
            "Walk through the Situation, your personal Actions, and the measurable Result."
        )
    return (
        f"Welcome to your technical interview for {role_name}{skill_context}. "
        "Describe how you would architect a core feature or API endpoint handling concurrent users, "
        "keeping database queries fast and preventing race conditions. What design trade-offs would you make?"
    )
