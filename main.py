import json
import sys

from requirement_extractor import extract_requirements
from tailor_engine import tailor_cv


def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py path/to/job_description.txt")
        sys.exit(1)

    job_path = sys.argv[1]
    with open(job_path) as f:
        job_text = f.read()

    print("Extracting requirements from job description...")
    requirements = extract_requirements(job_text)
    print(json.dumps(requirements, indent=2))

    print("\nTailoring CV to match...")
    tailored = tailor_cv(requirements)
    print(json.dumps(tailored, indent=2))

    out_path = "tailored_output.json"
    with open(out_path, "w") as f:
        json.dump({"requirements": requirements, "tailored": tailored}, f, indent=2)
    print(f"\nSaved combined output to {out_path}")


if __name__ == "__main__":
    main()
