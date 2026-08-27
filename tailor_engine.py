import json
import os
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()  # reads .env in the current working directory
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

with open(os.path.join(os.path.dirname(__file__), "cv_data.json")) as f:
    CV_DATA = json.load(f)


TAILOR_PROMPT = """You are tailoring a CV to a specific job. You must NOT invent, exaggerate, \
or add any skill, experience, or achievement that is not already present in the SOURCE CV DATA below. \
You may only: (1) select which projects/bullets to include or emphasise, (2) reorder them by relevance, \
(3) lightly reword existing bullets to use terminology from the job description, WITHOUT changing their \
factual content.

STRICT RULE ON PHRASING: Do NOT add interpretive comparisons that frame an activity as equivalent or \
"analogous" to a skill/requirement the candidate hasn't actually done (e.g. never write things like \
"analogous to case documentation" or "similar to X" or "which is essentially Y"). Describe only what the \
candidate concretely did, using the job's terminology where it genuinely and directly applies to that \
same action - never as a bridging comparison to something unlisted. If a bullet doesn't genuinely match \
job terminology without stretching, leave it worded plainly rather than forcing a connection.

SOURCE CV DATA (ground truth - do not go beyond this):
{cv_data}

JOB REQUIREMENTS (extracted from the posting):
{requirements}

Return ONLY valid JSON matching this schema:
{{
  "about": string,                     // pick the closest about_variant, lightly adapted (still 100% consistent with source)
  "top_skills_to_feature": [string],   // subset/reorder of source skills most relevant to this job, max 8
  "experience_order": [string],        // experience ids from source, most relevant first
  "experience_bullets": {{             // for each experience id used, its bullets reworded/reordered (same facts only)
    "<experience_id>": [string]
  }},
  "project_order": [string],           // project ids from source, most relevant first, max 4
  "project_text": {{                   // reworded project descriptions (same facts only), keyed by project id
    "<project_id>": string
  }},
  "match_notes": string                // 2-3 sentences: what matches well, and any real gaps vs the requirements
}}

Return ONLY the JSON object."""


def tailor_cv(requirements: dict) -> dict:
    """Produce a tailored CV structure given extracted job requirements."""
    prompt = TAILOR_PROMPT.format(
        cv_data=json.dumps(CV_DATA, indent=2),
        requirements=json.dumps(requirements, indent=2),
    )
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse tailoring JSON: {e}\nRaw response:\n{raw_text}")


if __name__ == "__main__":
    from requirement_extractor import extract_requirements

    sample_job = """
    Graduate Software Engineer - Ryanair Labs
    We're looking for a graduate software engineer to join our backend team.
    Required: Python, SQL, REST APIs, Git. Preferred: Flask or Django experience,
    exposure to CI/CD pipelines, familiarity with Agile workflows.
    """
    reqs = extract_requirements(sample_job)
    tailored = tailor_cv(reqs)
    print(json.dumps(tailored, indent=2))
