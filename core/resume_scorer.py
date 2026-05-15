import json
from config import GROQ_API_KEY, RESUME_CHAR_LIMIT
from utils.logger import log_score, log_error, log_checkpoint
from utils.groq_client import chat_with_fallback


def score_all_resumes(
    resumes: list[dict],
    parameters: list[dict],
    company_name: str,
    job_profile: str,
    web_summary: str,
) -> list[dict]:
    """
    Scores ALL resumes in a single LLM call so they are ranked relative to each other.
    Returns a list of dicts: {filename, display_name, score, strengths, gaps}.
    Raises RuntimeError on failure.
    """
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set in .env file.")

    param_lines = "\n".join(
        f"- {p['name']} (weight: {p['weight']}%): {p['description']}" for p in parameters
    )

    candidate_blocks = ""
    for i, resume in enumerate(resumes, 1):
        text = resume["text"]
        if len(text) > RESUME_CHAR_LIMIT:
            text = text[:RESUME_CHAR_LIMIT] + "\n[...truncated for token limit...]"
        candidate_blocks += f"\n--- CANDIDATE {i}: {resume['display_name']} ({resume['filename']}) ---\n"
        candidate_blocks += text
        candidate_blocks += "\n"

    prompt = f"""You are a strict, senior HR director shortlisting candidates for a competitive role.
You are evaluating {len(resumes)} candidates SIMULTANEOUSLY and must rank them relative to each other.

Company: {company_name}
Job Profile: {job_profile}

Context about the company and role:
{web_summary}

Evaluation Parameters (with weights):
{param_lines}

CANDIDATES TO EVALUATE:
{candidate_blocks}

CRITICAL INSTRUCTIONS — READ CAREFULLY:
- Score EACH candidate on EVERY parameter out of 10 using this strict rubric:
    * 9-10: Exceptional — directly matches or exceeds what the role demands
    * 7-8: Good — meets most requirements with minor gaps
    * 5-6: Average — partially meets requirements, notable gaps
    * 3-4: Below average — significant missing requirements
    * 1-2: Poor — almost no evidence of this quality in the resume
    * 0: Not found — zero evidence of this parameter in the resume
- If a parameter is completely absent from a resume (no CGPA, no certifications, no GitHub, etc.), score it 0 or 1. Do NOT assume or infer.
- Calculate each candidate's overall score out of 100 as the weighted sum of (parameter_score × weight / 10).
- YOU MUST DIFFERENTIATE: No two candidates should have the same overall score. The best candidate must score noticeably higher than the worst. If candidates are similar, you must still find what makes one better.
- The score range MUST be spread: the difference between the highest and lowest score should be at least 20 points.
- For each candidate write:
    * 3 to 5 STRENGTHS — concrete positives (mention university name, CGPA, company names, project names, certifications)
    * 3 to 5 GAPS — specific missing requirements, weaknesses, or red flags for this role
- Return ONLY a valid JSON array — one object per candidate in the same order as presented. No explanation, no markdown, no extra text.

Format:
[
  {{
    "candidate_index": 1,
    "filename": "exact_filename.pdf",
    "score": 87,
    "parameter_scores": [
      {{"name": "Parameter Name", "score": 9}},
      ...
    ],
    "strengths": [
      "Studied at IIT Bombay with a CGPA of 9.2, one of the top CS programs in India.",
      "Completed internship at Google, with direct exposure to large-scale distributed systems."
    ],
    "gaps": [
      "No AWS or cloud certifications despite the role requiring cloud deployment skills.",
      "Projects are mostly academic with no evidence of production deployment or real users."
    ]
  }},
  ...
]
"""

    truncated = [r["display_name"] for r in resumes if len(r["text"]) > RESUME_CHAR_LIMIT]
    log_checkpoint(
        f"Batch Evaluation Started — {len(resumes)} resumes × {len(parameters)} parameters",
        {
            "resumes": [r["display_name"] for r in resumes],
            "parameters": [f"{p['name']} ({p['weight']}%)" for p in parameters],
            "char_limit_per_resume": RESUME_CHAR_LIMIT,
            **({"truncated": truncated} if truncated else {}),
        },
    )

    last_error = None
    for attempt in range(1, 4):
        try:
            raw = chat_with_fallback(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
            )
            raw = _clean_json_array(raw)
            results = json.loads(raw)

            if not isinstance(results, list) or len(results) != len(resumes):
                raise ValueError(
                    f"Expected {len(resumes)} results from LLM, got {len(results) if isinstance(results, list) else 'non-list'}"
                )

            scored = []
            for i, (resume, result) in enumerate(zip(resumes, results)):
                score = max(0.0, min(100.0, float(result["score"])))
                strengths = result.get("strengths", [])
                gaps = result.get("gaps", [])
                if not isinstance(strengths, list):
                    strengths = [strengths]
                if not isinstance(gaps, list):
                    gaps = [gaps]
                parameter_scores = result.get("parameter_scores", [])
                log_score(resume["filename"], score, parameter_scores)
                scored.append({
                    "filename": resume["filename"],
                    "display_name": resume["display_name"],
                    "score": score,
                    "strengths": strengths,
                    "gaps": gaps,
                })

            return scored

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            last_error = e
            log_error(f"Batch Scoring JSON parse (attempt {attempt}/3)", e)
            if attempt == 3:
                break
        except RuntimeError as e:
            log_error("Batch Scoring", e)
            raise RuntimeError(f"Batch scoring failed: {e}") from e

    raise RuntimeError(f"Batch scoring failed after 3 attempts: {last_error}") from last_error


def score_resume(
    resume: dict,
    parameters: list[dict],
    company_name: str,
    job_profile: str,
    web_summary: str,
) -> dict:
    """
    Scores a single resume. Kept for unit testing purposes.
    In production, use score_all_resumes() instead.
    """
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set in .env file.")

    param_lines = "\n".join(
        f"- {p['name']} (weight: {p['weight']}%): {p['description']}" for p in parameters
    )

    prompt = f"""You are a strict, senior HR director shortlisting candidates for a competitive role.

Company: {company_name}
Job Profile: {job_profile}

Context about the company and role:
{web_summary}

Evaluation Parameters (with weights):
{param_lines}

Resume Text:
\"\"\"
{resume['text']}
\"\"\"

Instructions:
- Score the candidate rigorously on EACH parameter out of 10.
- Calculate the overall weighted score out of 100.
- Write 3 to 5 specific STRENGTHS with concrete details.
- Write 3 to 5 specific GAPS with honest criticism.
- Return ONLY a valid JSON object. No explanation, no markdown, no extra text.

Format:
{{
  "score": 72,
  "parameter_scores": [
    {{"name": "Parameter Name", "score": 7}},
    ...
  ],
  "strengths": ["Strength 1", "Strength 2"],
  "gaps": ["Gap 1", "Gap 2"]
}}
"""

    last_error = None
    for attempt in range(1, 4):
        try:
            raw = chat_with_fallback(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            raw = _clean_json_object(raw)
            result = json.loads(raw)
            score = max(0.0, min(100.0, float(result["score"])))
            strengths = result.get("strengths", [])
            gaps = result.get("gaps", [])
            if not isinstance(strengths, list):
                strengths = [strengths]
            if not isinstance(gaps, list):
                gaps = [gaps]
            parameter_scores = result.get("parameter_scores", [])
            log_score(resume["filename"], score, parameter_scores)
            return {
                "filename": resume["filename"],
                "display_name": resume["display_name"],
                "score": score,
                "strengths": strengths,
                "gaps": gaps,
            }
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            last_error = e
            log_error(f"Resume Scoring JSON parse (attempt {attempt}/3)", e, {"file": resume["filename"]})
            if attempt == 3:
                break
        except Exception as e:
            log_error("Resume Scoring", e, {"file": resume["filename"]})
            raise RuntimeError(f"Failed to score '{resume['filename']}': {e}") from e

    raise RuntimeError(f"Failed to score '{resume['filename']}' after 3 attempts: {last_error}") from last_error


def _strip_thinking(raw: str) -> str:
    """Remove <think>...</think> blocks produced by reasoning models (QwQ, DeepSeek-R1, etc.)."""
    import re
    return re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()


def _clean_json_array(raw: str) -> str:
    raw = _strip_thinking(raw)
    if "```" in raw:
        lines = raw.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        raw = "\n".join(lines)
    raw = raw.strip()
    start = raw.find("[")
    end = raw.rfind("]")
    if start != -1 and end != -1 and end > start:
        raw = raw[start:end + 1]
    return raw.strip()


def _clean_json_object(raw: str) -> str:
    raw = _strip_thinking(raw)
    if "```" in raw:
        lines = raw.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        raw = "\n".join(lines)
    raw = raw.strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        raw = raw[start:end + 1]
    return raw.strip()
