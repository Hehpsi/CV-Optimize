import json
import os
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()  # reads .env in the current working directory
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

EXTRACTION_PROMPT = """You are analysing a job description to extract structured, ATS-relevant requirements.

Return ONLY valid JSON (no markdown fences, no preamble) matching this schema:

{{
  "job_title": string,
  "company": string,
  "seniority": "internship" | "graduate" | "junior" | "mid" | "senior" | "unspecified",
  "required_skills": [string],       // hard requirements, explicitly stated
  "preferred_skills": [string],      // "nice to have" / "bonus" skills
  "keywords": [string],              // notable terms an ATS keyword-scan would look for
                                       // (tech names, methodologies, domain terms)
  "focus_area": "software_engineering" | "data_analytics" | "ai_ml" | "other",
  "summary": string                  // one sentence on what the role is really about
}}

Job description:
---
{job_text}
---

Return ONLY the JSON object."""


def extract_requirements(job_text: str) -> dict:
    """Call Claude to extract structured requirements from a job description."""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": EXTRACTION_PROMPT.format(job_text=job_text)}
        ],
    )
    raw_text = response.content[0].text.strip()
    # Defensive: strip markdown fences if the model adds them anyway
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse extraction JSON: {e}\nRaw response:\n{raw_text}")


if __name__ == "__main__":
    # Quick manual test
    sample_job = """
    Graduate Software Engineer - Ryanair Labs
    We're looking for a graduate software engineer to join our backend team.
    Required: Python, SQL, REST APIs, Git. Preferred: Flask or Django experience,
    exposure to CI/CD pipelines, familiarity with Agile workflows.
    """
    result = extract_requirements(sample_job)
    print(json.dumps(result, indent=2))
