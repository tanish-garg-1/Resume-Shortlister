import json
from config import GROQ_API_KEY
from utils.logger import log_parameters, log_error
from utils.groq_client import chat_with_fallback


def generate_parameters(company_name: str, job_profile: str, web_summary: str) -> list[dict]:
    """
    Asks the LLM to generate evaluation parameters and weights for the given
    company + job profile. Returns a list of dicts: [{name, weight, description}].
    Weights sum to 100.
    Raises RuntimeError on failure.
    """
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set in .env file.")

    prompt = f"""You are a senior HR director and expert technical recruiter at a top-tier company.

Your job is to generate a precise, granular set of resume evaluation parameters for shortlisting candidates.

Company: {company_name}
Job Profile: {job_profile}

Web Research Summary:
{web_summary}

Instructions:
- Generate between 12 and 18 evaluation parameters for this specific company and role.
- The following parameters are MANDATORY — you MUST include ALL of them:
    * Academic Institution — quality and reputation of universities/colleges attended
    * Academic Performance — CGPA, GPA, grades, class rank or academic honors
    * Relevant Coursework & Subjects — relevant subjects studied that match the role requirements
    * Certifications & Licenses — relevant certifications, online courses, professional licenses
    * Technical Skills & Tools — specific tools, languages, frameworks required for this role
    * Work Experience — total years, relevance, and seniority of past roles
    * Companies Worked At — prestige, industry relevance, and size of past employers
    * Projects Quality — quality, complexity, relevance, and real-world impact of projects built
    * Internships & Research — relevant internship or research experience
    * Leadership & Responsibilities — team lead roles, ownership, cross-functional work
    * Communication & Soft Skills — written, verbal, presentation, teamwork signals
    * Cultural Fit — alignment with the specific company's stated values and culture

- BEYOND the mandatory parameters, think deeply and independently about what ELSE matters for this specific role at this specific company. Do not limit yourself to any predefined list. Ask yourself:
    * What does a senior hiring manager at {company_name} specifically look for in a {job_profile} that most candidates miss?
    * What industry-specific skills, tools, or knowledge areas separate good candidates from great ones for this role?
    * What signals on a resume would immediately impress or disqualify a candidate for this exact position?
    * What soft skills, domain knowledge, or contextual awareness is critical for this role at this company's scale and culture?
    * Are there any niche certifications, frameworks, methodologies, or community contributions that are highly valued in this field?
    * Does this role require domain-specific knowledge (e.g. finance for a fintech role, biology for a biotech role, legal for a compliance role)?
    * What proof of work or portfolio signals would validate real ability for this role?
    * Are there any red flags or green flags specific to this role that a resume evaluator should watch for?
  Generate as many additional parameters as you judge necessary — typically 4 to 8 more — to build a complete, role-specific evaluation framework that a generic list would miss entirely.

- Assign a weight (integer) to each parameter based on how critical it is for THIS specific role. All weights MUST sum to exactly 100.
- Higher weight = more critical for this role (e.g. for an AI role, weight Technical Skills and Projects heavily; for a management role, weight Leadership and Communication heavily).
- Each parameter must have a short name and a specific one-sentence description of exactly what to look for.
- Return ONLY a valid JSON array. No explanation, no markdown, no extra text.

Format:
[
  {{"name": "Parameter Name", "weight": 8, "description": "Specific thing to look for in the resume."}},
  ...
]
"""

    last_error = None
    for attempt in range(1, 4):
        try:
            raw = chat_with_fallback(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
            )
            raw = _clean_json(raw)
            parameters = json.loads(raw)
            parameters = _normalize_weights(parameters)
            log_parameters(parameters)
            return parameters
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            last_error = e
            log_error(f"Parameter Generation (attempt {attempt}/3)", e)
            if attempt == 3:
                break
        except Exception as e:
            log_error("Parameter Generation", e)
            raise RuntimeError(f"Failed to generate parameters: {e}") from e

    raise RuntimeError(f"Failed to generate parameters after 3 attempts: {last_error}") from last_error


def _clean_json(raw: str) -> str:
    import re
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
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


def _normalize_weights(parameters: list[dict]) -> list[dict]:
    total = sum(p["weight"] for p in parameters)
    if total == 0:
        raise ValueError("LLM returned parameters with zero total weight.")
    if total != 100:
        scale = 100 / total
        running = 0
        for i, p in enumerate(parameters[:-1]):
            p["weight"] = round(p["weight"] * scale)
            running += p["weight"]
        parameters[-1]["weight"] = 100 - running
    return parameters
