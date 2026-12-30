# AI Resume Analyzer

## Purpose
- Upload a resume and a job description.
- The API returns a score, matched skills, missing skills, reasoning, token usage and cost.
- No real LLM is used (no API key). It uses a keyword method.
- The LLM call is a **stand-in**    ('fake_llm') to test retry and errors.

## Architecture

Client -> FastAPI -> checks -> LLM call with retry -> keyword match -> JSON

## Setup

```
pip install fastapi uvicorn
python-multipart python-dotenv 
httpx pymupdf tiktoken pytest
```

- Copy '.env.example' to '.env' and add your key.
- Never commit '.env'.

## Run

```
uvicorn task2_error_handling:app --reload
```

open http://127.0.0.1:8000/docs.
Health check: '/health'.

## Example curl

```
curl -X POST 
"http://127.0.0.1:8000/analyze"
-F "job_description = Required skills: Python, Django, SQL, Git"
-F "resume_file = @resume.txt"
```

Example response (example values):

```
{"candidate_name": "Priya Nair", "score": 50, "matched_skills": ["python", "django"], "missing_skills": ["sql", "git"], "mode": "keyword"}
```

## Tests
- 'python -m pytest -v' gives 8 passed, coverage 82%.

## Limitations
- Keyword method only, with 10 skills.
- The API still uses the old rule (JavaScript counts as Java).
- The 8 golden resumes are made up by me.

## Fairness note
- The score uses only skills, not name, gender, age or college.
- Bias can still happen. A human must make the final decision.