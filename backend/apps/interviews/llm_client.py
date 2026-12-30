"""
Optional LLM Advisory Client for GO StudentOS Mock Interviews & Career Mentor.

Ground rules strictly enforced:
1. Never computes, alters, or generates numeric readiness/rubric scores.
2. Never writes directly to the database.
3. Only proposes grounded natural-language guidance constrained to verified GO StudentOS context.
4. Falls back transparently to None when no API key (GEMINI_API_KEY / OPENAI_API_KEY) is configured.
"""

import json
from typing import Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings


def is_llm_configured() -> bool:
    return bool(
        getattr(settings, "GEMINI_API_KEY", "").strip()
        or getattr(settings, "OPENAI_API_KEY", "").strip()
    )


def _call_gemini(prompt: str) -> Optional[str]:
    api_key = str(getattr(settings, "GEMINI_API_KEY", "") or "").strip()
    if not api_key:
        return None
    model = str(getattr(settings, "LLM_MODEL", "") or "").strip() or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 450},
        }
    ).encode("utf-8")
    req = Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=12) as resp:
            if resp.status >= 400:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            return "".join(str(p.get("text", "")) for p in parts).strip() or None
    except (HTTPError, URLError, TimeoutError, ValueError, OSError):
        return None


def _call_openai(prompt: str) -> Optional[str]:
    api_key = str(getattr(settings, "OPENAI_API_KEY", "") or "").strip()
    if not api_key:
        return None
    model = str(getattr(settings, "LLM_MODEL", "") or "").strip() or "gpt-4o-mini"
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are GO StudentOS's strict, factual technical interviewer/mentor. "
                        "Never invent scores, companies, repositories, or user achievements not explicitly in context."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 450,
        }
    ).encode("utf-8")
    req = Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=12) as resp:
            if resp.status >= 400:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            choices = data.get("choices") or []
            if not choices:
                return None
            return str(choices[0].get("message", {}).get("content", "")).strip() or None
    except (HTTPError, URLError, TimeoutError, ValueError, OSError):
        return None


def _invoke_configured_llm(prompt: str) -> Optional[str]:
    if str(getattr(settings, "GEMINI_API_KEY", "") or "").strip():
        out = _call_gemini(prompt)
        if out:
            return out
    if str(getattr(settings, "OPENAI_API_KEY", "") or "").strip():
        return _call_openai(prompt)
    return None


def generate_llm_interview_followup(
    *,
    user_content: str,
    interview_type: str,
    role_name: str,
    analysis: Dict[str, object],
    role_skill_names: List[str],
    transcript_messages: List[Dict[str, str]],
) -> Optional[str]:
    """
    Returns an optional LLM-generated follow-up grounded strictly in the candidate's
    answer and deterministic analyzer findings, or None if unconfigured/unavailable.
    """
    if not is_llm_configured():
        return None

    history_snippet = "\n".join(
        f"- {m.get('role', 'user')}: {str(m.get('content', ''))[:300]}"
        for m in transcript_messages[-4:]
    )
    prompt = (
        f"Target Role: {role_name}\n"
        f"Interview Type: {interview_type}\n"
        f"Relevant Role Skills: {', '.join(role_skill_names[:6]) or 'General Software Engineering'}\n"
        f"Deterministic Answer Analysis: {json.dumps(analysis)}\n"
        f"Recent Transcript:\n{history_snippet}\n"
        f"Latest Candidate Answer:\n{user_content[:1200]}\n\n"
        "Respond concisely in 2-4 sentences: evaluate what technical/STAR concepts the candidate actually demonstrated, "
        "name one gap or unstated trade-off, and ask one sharp follow-up question. Never output numeric grades."
    )
    return _invoke_configured_llm(prompt)


def generate_llm_mentor_response(
    *,
    query: str,
    grounded_advice: str,
    citations: List[Dict[str, str]],
) -> Optional[str]:
    """
    Optionally phrases grounded mentor advice using the configured LLM while strictly
    constraining facts and metrics to GO StudentOS's precomputed deterministic analysis.
    """
    if not is_llm_configured():
        return None

    prompt = (
        "Using ONLY the verified GO StudentOS facts below, answer the student's question in 3-5 concise, practical sentences. "
        "Do NOT invent any score, percentage, company, certification, project, or job offer.\n\n"
        f"Student Question: {query[:800]}\n"
        f"Verified GO StudentOS Grounded Context:\n{grounded_advice}\n"
        f"Verified Citations: {json.dumps(citations)}"
    )
    return _invoke_configured_llm(prompt)
