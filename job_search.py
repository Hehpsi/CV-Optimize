"""
job_search.py

Manual job ingestion layer. Searches the Adzuna job API (official,
ToS-compliant - no scraping) for postings matching your criteria,
and saves each result as a plain-text job description file ready
to feed into main.py / render_cv.py.

Setup:
    Add to your .env file:
        ADZUNA_APP_ID=your_app_id
        ADZUNA_APP_KEY=your_app_key

Usage:
    python job_search.py "software engineer" --location "Dublin" --max 10
    python job_search.py "graduate software engineer" --location "Ireland" --days 3
"""

import argparse
import json
import os
import re
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.environ.get("ADZUNA_APP_ID")
APP_KEY = os.environ.get("ADZUNA_APP_KEY")
COUNTRY = "gb"  # Adzuna country code. NOTE: Adzuna has no Ireland ("ie") index -
# supported countries are gb, us, de, fr, au, nz, ca, in, pl, br, at, za, es, it,
# nl, sg, mx, ch. Using "gb" here returns real UK jobs, not Irish ones - there is
# no Adzuna dataset that covers the Irish market specifically.
BASE_URL = f"https://api.adzuna.com/v1/api/jobs/{COUNTRY}/search/1"

JOBS_DIR = "jobs"


def slugify(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[\s]+", "-", text)[:60]


def search_jobs(query: str, location: str = "", max_results: int = 10, max_days_old: int | None = None) -> list[dict]:
    if not APP_ID or not APP_KEY:
        print("ERROR: ADZUNA_APP_ID / ADZUNA_APP_KEY not found in environment or .env file.")
        sys.exit(1)

    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "results_per_page": min(max_results, 50),
        "what": query,
        "content-type": "application/json",
    }
    if location:
        params["where"] = location
    if max_days_old:
        params["max_days_old"] = max_days_old

    response = requests.get(BASE_URL, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()
    return data.get("results", [])


def save_jobs(jobs: list[dict]) -> list[str]:
    os.makedirs(JOBS_DIR, exist_ok=True)
    saved_paths = []

    for job in jobs:
        title = job.get("title", "unknown-role")
        company = job.get("company", {}).get("display_name", "unknown-company")
        job_id = job.get("id", "")
        location = job.get("location", {}).get("display_name", "")
        url = job.get("redirect_url", "")
        description = job.get("description", "")
        salary_min = job.get("salary_min")
        salary_max = job.get("salary_max")

        filename = f"{slugify(company)}_{slugify(title)}_{job_id}.txt"
        path = os.path.join(JOBS_DIR, filename)

        with open(path, "w", encoding="utf-8") as f:
            f.write(f"Job Title: {title}\n")
            f.write(f"Company: {company}\n")
            f.write(f"Location: {location}\n")
            if salary_min or salary_max:
                f.write(f"Salary: {salary_min} - {salary_max}\n")
            f.write(f"URL: {url}\n")
            f.write("\n---\n\n")
            f.write(description)

        saved_paths.append(path)

    return saved_paths


def main():
    parser = argparse.ArgumentParser(description="Search for jobs via Adzuna and save as text files.")
    parser.add_argument("query", help="Job search keywords, e.g. 'graduate software engineer'")
    parser.add_argument("--location", default="", help="Location filter, e.g. 'Dublin'")
    parser.add_argument("--max", type=int, default=10, help="Max number of results (default 10)")
    parser.add_argument("--days", type=int, default=None, help="Only show jobs posted in the last N days")
    args = parser.parse_args()

    print(f"Searching Adzuna for '{args.query}'"
          + (f" in {args.location}" if args.location else "")
          + "...")

    jobs = search_jobs(args.query, args.location, args.max, args.days)

    if not jobs:
        print("No jobs found. Try broadening your search terms or location.")
        return

    print(f"Found {len(jobs)} job(s). Saving to ./{JOBS_DIR}/ ...")
    paths = save_jobs(jobs)

    for job, path in zip(jobs, paths):
        title = job.get("title", "unknown")
        company = job.get("company", {}).get("display_name", "unknown")
        print(f"  - {company}: {title}\n    -> {path}")

    print(f"\nDone. {len(paths)} job description(s) saved.")
    print("Next: run main.py on any of these files, e.g.")
    print(f"  python main.py {paths[0]}")


if __name__ == "__main__":
    main()
