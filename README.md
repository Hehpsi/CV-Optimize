# CV Tailoring Engine (v1)

Structured CV + requirement extraction + tailoring engine. This is the
core "brain" of the job-application assistant - no scraping, no
auto-submit, no rendering to a document yet. Just: job text in,
tailored CV structure out.

## Setup

```bash
pip install anthropic
export ANTHROPIC_API_KEY="your-key-here"
```

## Files

- `cv_data.json` - your CV as structured, source-of-truth data. The
  tailoring engine can only select/reorder/reword from this - it can't
  add skills or experience that aren't here. Edit this file directly
  when your real CV changes.
- `requirement_extractor.py` - takes raw job description text, returns
  structured JSON (required/preferred skills, keywords, seniority,
  focus area).
- `tailor_engine.py` - takes those requirements + `cv_data.json`,
  returns a tailored CV structure (which bullets to feature, in what
  order, reworded to match the job's language).
- `main.py` - CLI glue: paste a job description into a `.txt` file,
  run it through both steps, get JSON out.

## Try it

```bash
echo "Graduate Software Engineer at Acme. Required: Python, SQL, REST APIs.
Preferred: Flask, CI/CD, Agile." > job.txt

python main.py job.txt
```

This prints the extracted requirements and the tailored CV JSON, and
saves both to `tailored_output.json`.

## What's next (not built yet)

1. **Render `tailored_output.json` into an actual CV document**
   (docx/PDF) using your existing formatting - this is the next
   thing to build so you get a real file, not just JSON.
2. **Job ingestion** - pulling job postings in automatically instead
   of pasting text in by hand.
3. **Review dashboard** - a small Flask UI to see the tailored CV,
   approve/edit it, and track what you've applied to.

## Design principle worth keeping

The tailoring engine is deliberately restricted to reordering and
lightly rewording your *existing* bullets - it's explicitly told not
to invent anything. Worth spot-checking the output against
`cv_data.json` early on to make sure that's holding, especially once
you start feeding it real job postings with very different language
than your CV.
