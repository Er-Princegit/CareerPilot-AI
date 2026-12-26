"""Configurable AI service for resume analysis and interview preparation.

Supports:
  - OpenAI / OpenAI-compatible Chat Completions API (AI_PROVIDER=openai or custom)
  - Google Gemini Generate Content API (AI_PROVIDER=gemini)
  - Transparent deterministic rule-based NLP fallback when no API key is configured
    or when an upstream provider call fails.

The service NEVER pretends live AI ran when it fell back to local rules.
"""

from __future__ import annotations

import json
import re
from typing import Any

import requests
from flask import current_app

# Curated technical & placement skill taxonomy (grouped by domain)
SKILL_TAXONOMY: dict[str, list[str]] = {
    "Languages": [
        "Python", "C", "C++", "Java", "JavaScript", "TypeScript", "SQL", "Go", "Rust",
        "Kotlin", "PHP", "Bash", "R",
    ],
    "Web Development": [
        "HTML", "CSS", "Flask", "Django", "FastAPI", "React", "Next.js", "Node.js",
        "Express", "Bootstrap", "Tailwind", "REST API", "GraphQL", "JWT", "AJAX",
    ],
    "Databases": [
        "MySQL", "PostgreSQL", "SQLite", "MongoDB", "Redis", "Firebase", "SQLAlchemy",
    ],
    "AI & ML": [
        "Machine Learning", "Deep Learning", "NLP", "Natural Language Processing",
        "Computer Vision", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy",
        "LLM", "Prompt Engineering", "RAG", "LangChain", "OpenAI API", "Generative AI",
        "Data Analysis", "Data Visualization",
    ],
    "CS Core": [
        "Data Structures", "Algorithms", "DSA", "OOP", "Object-Oriented Programming",
        "DBMS", "Operating Systems", "Computer Networks", "System Design", "Complexity Analysis",
    ],
    "Cloud & DevOps": [
        "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Linux", "CI/CD", "GitHub Actions",
        "Nginx", "Gunicorn",
    ],
    "Tools": [
        "Git", "GitHub", "Postman", "VS Code", "Jupyter", "Figma", "Unit Testing", "Pytest",
        "Chart.js", "Jira", "Agile",
    ],
}

# Canonical aliases so abbreviations normalize cleanly
SKILL_ALIASES: dict[str, str] = {
    "js": "JavaScript",
    "ts": "TypeScript",
    "postgres": "PostgreSQL",
    "sklearn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "rest": "REST API",
    "restful": "REST API",
    "restful api": "REST API",
    "rest apis": "REST API",
    "data structures and algorithms": "DSA",
    "object oriented programming": "OOP",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "genai": "Generative AI",
    "gen ai": "Generative AI",
    "html5": "HTML",
    "css3": "CSS",
    "nodejs": "Node.js",
    "node": "Node.js",
    "reactjs": "React",
    "tailwind css": "Tailwind",
    "tailwindcss": "Tailwind",
    "bootstrap 5": "Bootstrap",
    "github action": "GitHub Actions",
}

ALL_SKILLS = [s for group in SKILL_TAXONOMY.values() for s in group]

# Curated local interview question bank (used transparently when AI API is unavailable)
LOCAL_QUESTION_BANK: dict[str, list[dict[str, str]]] = {
    "Technical": [
        {
            "difficulty": "Easy",
            "topic": "Python & Flask",
            "question": "Explain the difference between a Flask Blueprint and putting all routes in a single app.py file.",
            "answer": "A Blueprint groups related routes, templates, and static assets into a modular component that is registered onto the main Flask application. It prevents circular imports, keeps large projects organized by feature (e.g., auth, dashboard, api), and improves team maintainability and testability.",
        },
        {
            "difficulty": "Easy",
            "topic": "SQL & Databases",
            "question": "What is the difference between INNER JOIN and LEFT JOIN in MySQL?",
            "answer": "INNER JOIN returns only rows that have matching values in both tables. LEFT JOIN returns all rows from the left table and the matching rows from the right table; when no match exists, right-table columns return NULL. For example, listing all students along with any applications they submitted requires a LEFT JOIN.",
        },
        {
            "difficulty": "Medium",
            "topic": "DSA",
            "question": "When would you choose a Hash Map over a Binary Search Tree?",
            "answer": "Choose a Hash Map when you need average O(1) lookup, insertion, and deletion without needing ordered traversal. Choose a balanced BST (O(log n)) when you need sorted order, range queries, predecessor/successor lookups, or guaranteed worst-case latency without hash collisions.",
        },
        {
            "difficulty": "Medium",
            "topic": "Web Security",
            "question": "How do parameterized SQL queries prevent SQL injection attacks?",
            "answer": "Parameterized queries send the SQL command structure and user-supplied values separately to the database driver. The database engine treats bound parameters strictly as literal data, never as executable SQL syntax, preventing payloads like `' OR 1=1 --` from altering query logic.",
        },
        {
            "difficulty": "Medium",
            "topic": "DBMS",
            "question": "What is database indexing, and what trade-off does it introduce?",
            "answer": "An index (typically a B-tree) speeds up SELECT lookups, WHERE filters, and JOIN operations on indexed columns by avoiding full table scans. The trade-off is additional disk storage and slightly slower INSERT, UPDATE, and DELETE operations because the database must keep the index updated.",
        },
        {
            "difficulty": "Hard",
            "topic": "AI Engineering",
            "question": "How would you design a graceful fallback when an external LLM API times out or hits rate limits?",
            "answer": "Wrap provider calls with strict timeouts and bounded exponential backoff for transient errors (429/5xx). If retries fail or no API key is present, fall back to a deterministic local strategy (e.g., keyword taxonomy matching or cached templates), log the failure without exposing secrets, and explicitly label the fallback response in the UI so users are never misled.",
        },
    ],
    "HR": [
        {
            "difficulty": "Easy",
            "topic": "Introduction",
            "question": "Tell me about yourself and one technical project you are proud of.",
            "answer": "Use a 60–90 second structure: Present (B.Tech CSE student focused on full-stack & AI), Project Proof (problem solved, stack used, concrete engineering choice like modular Flask + MySQL + fallback AI), and Future (why this role fits your growth).",
        },
        {
            "difficulty": "Medium",
            "topic": "Problem Solving",
            "question": "Describe a challenging bug you encountered in a project and how you resolved it.",
            "answer": "Apply the STAR method (Situation, Task, Action, Result): explain the symptom clearly, describe how you isolated the root cause using logs/unit tests rather than guessing, state the exact fix, and share what habit or test you added so it would not recur.",
        },
        {
            "difficulty": "Medium",
            "topic": "Teamwork",
            "question": "How do you handle disagreements about technical decisions within a project team?",
            "answer": "Focus on trade-offs instead of personal preference: clarify requirements, compare options on maintainability, performance, and delivery time, listen actively to teammates' constraints, and agree on a small experiment or benchmark when uncertain.",
        },
        {
            "difficulty": "Easy",
            "topic": "Career Goals",
            "question": "Why are you interested in combining full-stack development with AI engineering?",
            "answer": "Explain that strong models alone do not create user value unless wrapped in reliable APIs, secure data pipelines, and intuitive interfaces. Combining both lets you ship practical end-to-end systems that solve real user problems.",
        },
    ],
    "System Design": [
        {
            "difficulty": "Medium",
            "topic": "Architecture",
            "question": "Design a multi-user Job Application Tracker where users must only access their own data.",
            "answer": "Store applications with a non-null `user_id` foreign key indexed alongside `status` and `application_date`. Enforce authentication on every route, derive `user_id` strictly from the verified server-side session (never from client payloads), scope every SELECT/UPDATE/DELETE with `WHERE id = ? AND user_id = ?`, and return 404/403 for unauthorized IDs.",
        },
        {
            "difficulty": "Hard",
            "topic": "File Pipeline",
            "question": "How would you securely handle PDF resume uploads and text extraction at scale?",
            "answer": "Validate file extension, max size, and `%PDF-` magic bytes before saving under a UUID filename outside the public web root. Process text extraction and LLM calls asynchronously via a task queue (e.g., Celery/Redis) so web workers stay responsive, store extracted text safely, and allow users to delete uploaded files anytime.",
        },
    ],
}


def get_ai_status() -> dict[str, Any]:
    """Expose honest provider configuration status to the UI and API."""
    provider = current_app.config.get("AI_PROVIDER", "auto").lower()
    api_key = current_app.config.get("AI_API_KEY", "")
    model = current_app.config.get("AI_MODEL", "")
    base_url = current_app.config.get("AI_BASE_URL", "")

    if provider == "none" or not api_key:
        return {
            "configured": False,
            "provider": "Local Rule-Based Engine",
            "model": "deterministic-taxonomy-v1",
            "mode": "rule-based-fallback",
            "note": "No AI API key configured. Using transparent local NLP/keyword matching and curated question bank.",
        }

    resolved = provider
    if resolved == "auto":
        resolved = "gemini" if api_key.startswith("AIza") else "openai"

    default_model = "gemini-2.0-flash" if resolved == "gemini" else "gpt-4o-mini"
    return {
        "configured": True,
        "provider": resolved,
        "model": model or default_model,
        "base_url": base_url,
        "mode": "ai-live",
        "note": f"Configured for live {resolved} requests with automatic fallback if unreachable.",
    }


def _extract_skills(text: str) -> list[str]:
    """Extract normalized technical skills using word-boundary regex matching."""
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    lower = text.lower()

    # Exact canonical skills
    for skill in ALL_SKILLS:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])"
        # Special guard for single-letter 'C' and 'R' to reduce false positives
        if skill in {"C", "R"}:
            pattern = r"(?<![A-Za-z0-9_/.-])" + re.escape(skill) + r"(?=\s*[,/|)&;+]|\s+programming|\s+language|\s*$)"
        if re.search(pattern, text, re.IGNORECASE if len(skill) > 2 else 0):
            if skill not in seen:
                seen.add(skill)
                found.append(skill)

    # Aliases
    for alias, canonical in SKILL_ALIASES.items():
        pattern = r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])"
        if re.search(pattern, lower) and canonical not in seen:
            seen.add(canonical)
            found.append(canonical)

    return found


def _extract_json_block(raw_text: str) -> dict[str, Any] | list[Any] | None:
    """Safely parse JSON even if wrapped in Markdown code fences."""
    cleaned = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None


def _call_llm(system_prompt: str, user_prompt: str) -> tuple[str | None, str]:
    """Call configured LLM provider with bounded timeout. Returns (text, provider_label)."""
    status = get_ai_status()
    if not status["configured"]:
        return (None, "Local Rule-Based Engine")

    provider = status["provider"]
    api_key = current_app.config["AI_API_KEY"]
    model = status["model"]
    base_url = status.get("base_url") or ""

    try:
        if provider == "gemini":
            endpoint = (
                base_url
                or f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            )
            resp = requests.post(
                endpoint,
                params={"key": api_key},
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1200},
                },
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return (text, f"Gemini ({model})")

        # OpenAI or OpenAI-compatible custom endpoint
        endpoint = base_url or "https://api.openai.com/v1/chat/completions"
        resp = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        return (text, f"{provider.title()} ({model})")
    except Exception:
        return (None, "Local Rule-Based Engine (Upstream Fallback)")


def _local_resume_analysis(resume_text: str, job_description: str, target_role: str) -> dict[str, Any]:
    resume_skills = _extract_skills(resume_text)
    jd_skills = _extract_skills(f"{target_role}\n{job_description}")

    resume_set = set(resume_skills)
    matched = [s for s in jd_skills if s in resume_set]
    missing = [s for s in jd_skills if s not in resume_set]

    # Score explanation & weighted heuristic
    if jd_skills:
        skill_ratio = len(matched) / len(jd_skills)
        skill_score = round(skill_ratio * 70)
    else:
        skill_score = min(50, len(resume_skills) * 6)

    lower_resume = resume_text.lower()
    structure_points = 0
    structure_notes: list[str] = []
    checks = [
        ("education", "Education section", 6),
        ("project", "Projects section", 8),
        ("experience", "Experience / internship mentions", 6),
        ("github", "GitHub portfolio link", 5),
        ("linkedin", "LinkedIn profile link", 5),
    ]
    for keyword, label, pts in checks:
        if keyword in lower_resume:
            structure_points += pts
        else:
            structure_notes.append(f"Consider adding a clear {label} to strengthen recruiter scanning.")

    score = max(0, min(100, skill_score + structure_points))

    # Quantified impact check
    has_numbers = bool(re.search(r"\b\d+\s*(%|\+|x|users|ms|seconds|projects|tests|endpoints)\b", lower_resume))
    suggestions: list[str] = []
    if missing:
        top_missing = ", ".join(missing[:5])
        suggestions.append(
            f"Address key missing skills from the target description: {top_missing}. Add them only where backed by real projects or coursework."
        )
    if not has_numbers:
        suggestions.append(
            "Quantify project outcomes using concrete metrics (e.g., API test count, response time, dataset size, or users served)."
        )
    suggestions.extend(structure_notes[:3])
    if len(resume_text.split()) < 120:
        suggestions.append(
            "Resume text looks concise. Expand project bullet points with action verbs, technologies used, and measurable results."
        )
    if not suggestions:
        suggestions.append("Strong keyword alignment detected. Tailor your top 2 project bullets specifically to the target role's responsibilities.")

    if jd_skills:
        explanation = (
            f"Matched {len(matched)} of {len(jd_skills)} skills identified in the job description "
            f"({skill_score}/70 skill-alignment points) plus {structure_points}/30 resume-structure points."
        )
    else:
        explanation = (
            f"No specific job-description skills were provided, so the score combines {skill_score}/50 breadth points "
            f"({len(resume_skills)} detected skills) and {structure_points}/30 resume-structure points."
        )

    return {
        "match_score": score,
        "score_explanation": explanation,
        "extracted_skills": resume_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "suggestions": suggestions,
        "analysis_mode": "rule-based-fallback",
        "provider_name": "Local Rule-Based Engine",
    }


def analyze_resume(resume_text: str, job_description: str = "", target_role: str = "") -> dict[str, Any]:
    """Analyze resume text against an optional job description.

    Uses live LLM when configured; otherwise falls back cleanly and honestly
    to deterministic taxonomy matching.
    """
    local_result = _local_resume_analysis(resume_text, job_description, target_role)

    status = get_ai_status()
    if not status["configured"]:
        return local_result

    system_prompt = (
        "You are an expert technical recruiter and career coach. "
        "Return ONLY valid JSON with keys: match_score (int 0-100), score_explanation (string), "
        "extracted_skills (list of strings), matched_skills (list of strings), "
        "missing_skills (list of strings), suggestions (list of 3-6 concise actionable strings). "
        "Be honest and grounded strictly in the provided resume text; never invent candidate experience."
    )
    user_prompt = (
        f"Target Role: {target_role or 'Software Engineering / AI'}\n\n"
        f"Job Description:\n{job_description[:3500] or 'Not provided'}\n\n"
        f"Resume Text:\n{resume_text[:5500]}"
    )

    raw_response, provider_label = _call_llm(system_prompt, user_prompt)
    if not raw_response:
        local_result["provider_name"] = provider_label
        return local_result

    parsed = _extract_json_block(raw_response)
    if not isinstance(parsed, dict):
        local_result["provider_name"] = "Local Rule-Based Engine (Malformed AI Output)"
        return local_result

    try:
        score = max(0, min(100, int(parsed.get("match_score", local_result["match_score"]))))
    except (TypeError, ValueError):
        score = local_result["match_score"]

    return {
        "match_score": score,
        "score_explanation": str(parsed.get("score_explanation") or local_result["score_explanation"])[:1200],
        "extracted_skills": [str(s)[:80] for s in parsed.get("extracted_skills", local_result["extracted_skills"])][:40],
        "matched_skills": [str(s)[:80] for s in parsed.get("matched_skills", local_result["matched_skills"])][:30],
        "missing_skills": [str(s)[:80] for s in parsed.get("missing_skills", local_result["missing_skills"])][:30],
        "suggestions": [str(s)[:300] for s in parsed.get("suggestions", local_result["suggestions"])][:8],
        "analysis_mode": "ai-live",
        "provider_name": provider_label,
    }


def _local_interview_questions(
    category: str,
    difficulty: str,
    job_description: str,
    count: int,
) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []

    if category == "Job Description" and job_description.strip():
        jd_skills = _extract_skills(job_description)
        for skill in jd_skills[:count]:
            results.append(
                {
                    "category": "Job Description",
                    "difficulty": difficulty if difficulty != "All" else "Medium",
                    "topic": skill,
                    "question": f"How have you applied {skill} in a real project, and what trade-offs did you consider?",
                    "answer": (
                        f"Structure your response around one specific project using {skill}: "
                        f"1) why {skill} was selected over alternatives, 2) one concrete implementation or debugging challenge, "
                        f"3) measurable outcome, and 4) what you would improve in version 2."
                    ),
                }
            )
        if len(results) >= count:
            return results[:count]

    pool = LOCAL_QUESTION_BANK.get(category) or (
        LOCAL_QUESTION_BANK["Technical"] + LOCAL_QUESTION_BANK["HR"] + LOCAL_QUESTION_BANK["System Design"]
    )
    filtered = [q for q in pool if difficulty == "All" or q["difficulty"] == difficulty]
    if not filtered:
        filtered = pool

    for item in filtered:
        if len(results) >= count:
            break
        results.append(
            {
                "category": category if category != "Job Description" else "Technical",
                "difficulty": item["difficulty"],
                "topic": item["topic"],
                "question": item["question"],
                "answer": item["answer"],
            }
        )
    return results[:count]


def generate_interview_questions(
    category: str = "Technical",
    difficulty: str = "Medium",
    topic: str = "",
    job_description: str = "",
    count: int = 4,
) -> dict[str, Any]:
    """Generate categorized interview questions with model answers."""
    count = max(1, min(8, count))
    status = get_ai_status()

    if not status["configured"]:
        return {
            "questions": _local_interview_questions(category, difficulty, job_description, count),
            "analysis_mode": "rule-based-fallback",
            "provider_name": "Local Question Bank",
        }

    system_prompt = (
        "You are a senior technical interviewer preparing a B.Tech CSE student for campus placements. "
        "Return ONLY a valid JSON array of objects, each with keys: "
        "category (Technical|HR|Job Description|System Design), difficulty (Easy|Medium|Hard), "
        "topic (short string), question (string), answer (concise structured model answer)."
    )
    user_prompt = (
        f"Generate {count} interview questions.\n"
        f"Category: {category}\n"
        f"Difficulty: {difficulty}\n"
        f"Topic focus: {topic or 'General software engineering / AI'}\n"
        f"Job Description:\n{job_description[:2500] or 'Not provided'}"
    )

    raw_response, provider_label = _call_llm(system_prompt, user_prompt)
    if not raw_response:
        return {
            "questions": _local_interview_questions(category, difficulty, job_description, count),
            "analysis_mode": "rule-based-fallback",
            "provider_name": provider_label,
        }

    parsed = _extract_json_block(raw_response)
    if not isinstance(parsed, list) or not parsed:
        return {
            "questions": _local_interview_questions(category, difficulty, job_description, count),
            "analysis_mode": "rule-based-fallback",
            "provider_name": "Local Question Bank (Malformed AI Output)",
        }

    normalized = []
    for item in parsed[:count]:
        if not isinstance(item, dict) or not item.get("question"):
            continue
        cat = str(item.get("category", category))
        if cat not in {"Technical", "HR", "Job Description", "System Design"}:
            cat = category if category in {"Technical", "HR", "Job Description", "System Design"} else "Technical"
        diff = str(item.get("difficulty", difficulty))
        if diff not in {"Easy", "Medium", "Hard"}:
            diff = "Medium"
        normalized.append(
            {
                "category": cat,
                "difficulty": diff,
                "topic": str(item.get("topic") or topic or "General")[:100],
                "question": str(item["question"])[:1000],
                "answer": str(item.get("answer") or "Outline your approach clearly with an example.")[:2500],
            }
        )

    if not normalized:
        return {
            "questions": _local_interview_questions(category, difficulty, job_description, count),
            "analysis_mode": "rule-based-fallback",
            "provider_name": "Local Question Bank (Empty AI Output)",
        }

    return {
        "questions": normalized,
        "analysis_mode": "ai-live",
        "provider_name": provider_label,
    }


def generate_learning_recommendations(
    skills: list[dict[str, Any]],
    missing_skills: list[str],
) -> list[dict[str, str]]:
    """Build actionable learning recommendations from tracked skill gaps and JD misses."""
    recs: list[dict[str, str]] = []
    tracked_lower = {s["skill_name"].lower() for s in skills}

    for miss in missing_skills:
        if miss.lower() not in tracked_lower:
            recs.append(
                {
                    "skill": miss,
                    "reason": "Appeared in your recent resume/JD gap analysis but is not tracked yet.",
                    "action": f"Add {miss} to your tracker and build one focused mini-project or lab exercise.",
                    "priority": "High",
                }
            )

    sorted_gaps = sorted(
        [s for s in skills if s["progress"] < s["target_level"]],
        key=lambda item: (0 if item["priority"] == "High" else 1, -(item["target_level"] - item["progress"])),
    )
    for skill in sorted_gaps[:5]:
        gap = skill["target_level"] - skill["progress"]
        recs.append(
            {
                "skill": skill["skill_name"],
                "reason": f"Currently {skill['progress']}% vs {skill['target_level']}% target ({gap}% gap).",
                "action": f"Schedule 3–4 focused practice sessions covering core {skill['skill_name']} concepts and interview problems.",
                "priority": skill["priority"],
            }
        )

    return recs[:6]
