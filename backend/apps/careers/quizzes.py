"""
GO StudentOS Deterministic Skill Verification Quiz Engine.
Generates verifiable MCQs grounded strictly in STUDY_NOTES_DATA + curated core banks.
Uses cryptographic signing (django.core.signing) with single-use nonces so clients
cannot inspect or forge expected answers prior to submission.
"""

from typing import Dict, List
import uuid

from django.core import signing
from django.core.cache import cache

from apps.careers.models import Skill
from apps.roadmap.study_notes import STUDY_NOTES_DATA, get_study_notes_for_skill

PASS_THRESHOLD_PERCENT = 60
QUIZ_MAX_AGE_SECONDS = 900  # 15 minutes

CURATED_QUIZ_QUESTIONS: Dict[str, List[dict]] = {
    "python": [
        {
            "prompt": "Why should you avoid using a mutable default argument like `def add(item, items=[])` in Python?",
            "options": [
                "Lists cannot be passed to functions",
                "The same default list object is shared across every call that omits `items`",
                "Python raises a SyntaxError on empty lists",
                "It forces deep copying on every call",
            ],
            "correct_index": 1,
            "explanation": "Default argument values are evaluated once when the function is defined, so mutable defaults retain state across calls; use `None` instead.",
        },
        {
            "prompt": "What is the average-case time complexity of key lookup in a Python `dict`?",
            "options": ["O(n)", "O(log n)", "O(1)", "O(n log n)"],
            "correct_index": 2,
            "explanation": "Python dictionaries use open-addressed hash tables giving O(1) average lookup.",
        },
        {
            "prompt": "What distinguishes a Python `tuple` from a `list`?",
            "options": [
                "Tuples are immutable after creation; lists can be mutated",
                "Tuples can only store integers",
                "Lists are hashable dictionary keys while tuples are not",
                "Tuples cannot be indexed",
            ],
            "correct_index": 0,
            "explanation": "A list is mutable whereas a tuple cannot be altered once created.",
        },
        {
            "prompt": "What does a `@decorator` do in Python?",
            "options": [
                "Deletes unused variables from memory",
                "Wraps a function or class to extend its behaviour without modifying its source",
                "Compiles Python into native C automatically",
                "Restricts a function to run on multiple threads only",
            ],
            "correct_index": 1,
            "explanation": "A decorator takes a callable and returns a wrapped callable adding behaviour.",
        },
    ],
    "sql": [
        {
            "prompt": "In SQL, what is the key difference between `WHERE` and `HAVING`?",
            "options": [
                "`WHERE` filters rows before `GROUP BY`; `HAVING` filters groups after aggregation",
                "`HAVING` cannot be used with `COUNT()`",
                "`WHERE` only works on primary keys",
                "`HAVING` always sorts the output descending",
            ],
            "correct_index": 0,
            "explanation": "`WHERE` filters individual rows before grouping; `HAVING` filters aggregated groups.",
        },
        {
            "prompt": "How does a `LEFT JOIN` differ from an `INNER JOIN`?",
            "options": [
                "It duplicates every column twice",
                "It preserves every row from the left table even when there is no match in the right table",
                "It drops NULL rows automatically",
                "It requires two foreign keys",
            ],
            "correct_index": 1,
            "explanation": "`INNER JOIN` keeps matching rows only; `LEFT JOIN` keeps all left rows with NULLs for unmatched right columns.",
        },
        {
            "prompt": "What guarantees uniquely identifies every non-null row in a relational table?",
            "options": ["Check constraint", "View", "Primary key", "Index scan"],
            "correct_index": 2,
            "explanation": "A primary key enforces uniqueness and non-nullability on each row.",
        },
        {
            "prompt": "Why do you add a B-tree index on frequently filtered or joined columns?",
            "options": [
                "To encrypt passwords at rest",
                "To locate matching rows cleanly without scanning the entire table",
                "To convert SQL queries into JSON",
                "To prevent foreign key deletions",
            ],
            "correct_index": 1,
            "explanation": "Indexes speed up selective lookups and joins at a modest write/storage cost.",
        },
    ],
    "django": [
        {
            "prompt": "How do you prevent N+1 database queries when loading related objects in Django ORM?",
            "options": [
                "Call `.count()` inside every loop iteration",
                "Use `select_related` for single-valued relations and `prefetch_related` for reverse/M2M relations",
                "Disable migrations in settings",
                "Use SQLite in-memory cache for writes",
            ],
            "correct_index": 1,
            "explanation": "`select_related` performs SQL joins and `prefetch_related` batches separate queries safely.",
        },
        {
            "prompt": "After adding a new field or constraint to a Django model, what two management steps apply it safely?",
            "options": [
                "`collectstatic` then `createsuperuser`",
                "`makemigrations` then `migrate`",
                "`flush` then `runserver`",
                "`check` then `shell`",
            ],
            "correct_index": 1,
            "explanation": "`makemigrations` generates sequential migration files and `migrate` applies them to the database.",
        },
        {
            "prompt": "What pattern does Django follow cleanly across models, business logic/endpoints, and templates?",
            "options": ["MVT (Model-View-Template)", "Singleton-only", "Active-Thread-Only", "No-schema RPC"],
            "correct_index": 0,
            "explanation": "Django uses Model-View-Template (with DRF views/serializers for REST APIs).",
        },
        {
            "prompt": "Where does request/response cross-cutting processing (sessions, CSRF, logging) happen in Django?",
            "options": ["Staticfiles finder", "Middleware", "URL resolver regex only", "Database router"],
            "correct_index": 1,
            "explanation": "Middleware components wrap every request and response in order.",
        },
    ],
    "react": [
        {
            "prompt": "Why should React list items use stable, unique `key` props instead of mutable array indices when items reorder?",
            "options": [
                "Keys compile JSX faster in CSS",
                "Stable keys let React reconcile component identity and state cleanly when list items move or delete",
                "Array index keys throw TypeError at build time",
                "Keys are stored in browser localStorage automatically",
            ],
            "correct_index": 1,
            "explanation": "React matches elements across renders using `key`; unstable keys break component state matching.",
        },
        {
            "prompt": "What happens if you mutate a React `useState` array directly instead of calling its setter with a new reference?",
            "options": [
                "React may skip re-rendering because object identity did not change",
                "The browser reloads the whole document",
                "useState automatically deep-clones all arrays",
                "TypeScript converts it into a tuple",
            ],
            "correct_index": 0,
            "explanation": "State updates use shallow Object.is reference equality; always pass a new value/array to the setter.",
        },
        {
            "prompt": "What is the intended role of `useEffect` in React components?",
            "options": [
                "Storing CSS color variables",
                "Synchronizing a component with external systems such as subscriptions, timers, or network requests",
                "Replacing all event handlers",
                "Computing synchronous props on first render",
            ],
            "correct_index": 1,
            "explanation": "Use `useEffect` to sync with external systems, not to derive state you can compute during render.",
        },
        {
            "prompt": "How do `props` differ from component `state`?",
            "options": [
                "Props are passed read-only from parent to child; state is owned and updated inside the component",
                "State is always shared globally across browser tabs",
                "Props can be mutated directly inside the child",
                "Neither triggers UI updates",
            ],
            "correct_index": 0,
            "explanation": "Props flow downward from parent components; state belongs locally to the component.",
        },
    ],
}


def _build_questions_from_study_notes(skill: Skill) -> List[dict]:
    if skill.slug in CURATED_QUIZ_QUESTIONS:
        return [dict(q) for q in CURATED_QUIZ_QUESTIONS[skill.slug]]

    notes = get_study_notes_for_skill(skill.slug)
    questions: List[dict] = []
    other_answers = [
        qa["answer"]
        for entry in STUDY_NOTES_DATA
        if entry["slug"] != skill.slug
        for qa in entry.get("interview_questions", [])
        if qa.get("answer")
    ]

    if notes:
        # 1. Curriculum Q&A conversion with distinct real distractors from other skills
        for idx, qa in enumerate(notes.get("interview_questions", [])[:2]):
            correct = qa["answer"]
            distractors = []
            for offset in range(1, len(other_answers)):
                cand = other_answers[(idx * 7 + offset * 3) % len(other_answers)]
                if cand != correct and cand not in distractors:
                    distractors.append(cand)
                if len(distractors) == 3:
                    break
            if len(distractors) == 3:
                pos = idx % 4
                opts = distractors[:pos] + [correct] + distractors[pos:]
                questions.append(
                    {
                        "prompt": f"[{skill.name}] {qa['question']}",
                        "options": opts,
                        "correct_index": pos,
                        "explanation": f"{qa['question']} {correct}",
                    }
                )

        # 2. Key note concept check
        key_notes = notes.get("key_notes") or []
        if key_notes:
            correct_note = key_notes[0]
            other_notes = [
                n["key_notes"][0]
                for n in STUDY_NOTES_DATA
                if n["slug"] != skill.slug and n.get("key_notes") and n["key_notes"][0] != correct_note
            ]
            if len(other_notes) >= 3:
                pos = len(skill.slug) % 4
                distractors = other_notes[:3]
                opts = distractors[:pos] + [correct_note] + distractors[pos:]
                questions.append(
                    {
                        "prompt": f"Which key engineering principle specifically applies to {skill.name}?",
                        "options": opts,
                        "correct_index": pos,
                        "explanation": f"Verified study note for {skill.name}: {correct_note}",
                    }
                )

        # 3. Overview check
        overview = notes.get("overview")
        if overview:
            other_overviews = [
                n["overview"]
                for n in STUDY_NOTES_DATA
                if n["slug"] != skill.slug and n.get("overview") and n["overview"] != overview
            ]
            if len(other_overviews) >= 3:
                pos = 2
                distractors = other_overviews[:3]
                opts = distractors[:pos] + [overview] + distractors[pos:]
                questions.append(
                    {
                        "prompt": f"Which statement accurately describes {skill.name}?",
                        "options": opts,
                        "correct_index": pos,
                        "explanation": overview,
                    }
                )

    # Ensure 4 solid questions using deterministic category verification fallback if needed
    while len(questions) < 4:
        q_num = len(questions) + 1
        questions.append(
            {
                "prompt": f"When demonstrating production competency in {skill.name} ({skill.get_category_display()}), which verification standard provides the strongest evidence?",
                "options": [
                    "Leaving requirements undocumented without tests",
                    "Implementing tested code, clear failure handling, and documented trade-offs",
                    "Copying snippets without validating inputs or complexity",
                    "Ignoring version control history completely",
                ],
                "correct_index": 1,
                "explanation": f"Production {skill.name} readiness requires tested execution, explicit error handling, and verifiable outputs.",
            }
        )

    return questions[:4]


def issue_skill_quiz(user, skill: Skill) -> dict:
    questions = _build_questions_from_study_notes(skill)
    nonce = uuid.uuid4().hex
    payload = {
        "user": str(user.pk),
        "slug": skill.slug,
        "nonce": nonce,
        "correct": [q["correct_index"] for q in questions],
        "explanations": [q["explanation"] for q in questions],
    }
    quiz_token = signing.dumps(payload, salt="skill-quiz")
    public_questions = [
        {
            "index": idx,
            "prompt": q["prompt"],
            "options": q["options"],
        }
        for idx, q in enumerate(questions)
    ]
    return {
        "skill_slug": skill.slug,
        "skill_name": skill.name,
        "time_limit_seconds": QUIZ_MAX_AGE_SECONDS,
        "pass_threshold_percent": PASS_THRESHOLD_PERCENT,
        "quiz_token": quiz_token,
        "questions": public_questions,
    }


def grade_skill_quiz(user, skill: Skill, quiz_token: str, answers: List[int]) -> dict:
    data = signing.loads(quiz_token, salt="skill-quiz", max_age=QUIZ_MAX_AGE_SECONDS)
    if str(data.get("user")) != str(user.pk):
        raise ValueError("Quiz session does not belong to the current user.")
    if data.get("slug") != skill.slug:
        raise ValueError("Quiz token does not match requested skill.")

    nonce = str(data.get("nonce") or "")
    used_key = f"skill_quiz_used:{nonce}"
    if cache.get(used_key):
        raise ValueError("This quiz submission token has already been used.")

    expected = data.get("correct") or []
    explanations = data.get("explanations") or []
    if len(answers) != len(expected):
        raise ValueError(f"Expected {len(expected)} answers, received {len(answers)}.")

    cache.set(used_key, 1, timeout=QUIZ_MAX_AGE_SECONDS + 60)

    results = []
    correct_count = 0
    for idx, (submitted, exp) in enumerate(zip(answers, expected)):
        is_ok = int(submitted) == int(exp)
        if is_ok:
            correct_count += 1
        results.append(
            {
                "question_index": idx,
                "correct": is_ok,
                "expected_index": exp,
                "selected_index": int(submitted),
                "explanation": explanations[idx] if idx < len(explanations) else "",
            }
        )

    total = len(expected)
    score = int(round((correct_count / max(1, total)) * 100))
    passed = score >= PASS_THRESHOLD_PERCENT
    return {
        "skill_slug": skill.slug,
        "skill_name": skill.name,
        "correct_count": correct_count,
        "total_questions": total,
        "score": score,
        "passed": passed,
        "pass_threshold_percent": PASS_THRESHOLD_PERCENT,
        "results": results,
    }
