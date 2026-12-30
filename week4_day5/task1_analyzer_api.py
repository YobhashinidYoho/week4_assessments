import os, json
import pymupdf, tiktoken
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, HTTPException

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

app = FastAPI(title = "AI Resume Analyzer")
enc = tiktoken.get_encoding("cl100k_base")

skills_list = ["python", "django", "sql", "git", "excel", "power bi", "statistics", "docker", "java", "html"]
max_size = 2 * 1024 * 1024

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze")
def analyze(job_description: str = Form(...),
                  resume_text: str = Form(None),
                  resume_file: UploadFile = File(None)):
    if resume_file:
        name = resume_file.filename.lower()
        if not (name.endswith(".pdf") or name.endswith(".txt")):
            raise HTTPException(status_code=415, detail="Only pdf or txt file are allowed")
        data = resume_file.file.read()
        if len(data) > max_size:
            raise HTTPException(status_code=413, detail="File too big (max 2 MB)")
        if name.endswith(".pdf"):
                doc = pymupdf.open(stream=data, filetype="pdf")
                text = ""
                for page in doc:
                    text = text + page.get_text()
        else:
            text = data.decode("utf-8")
    elif resume_text:
        text = resume_text
    else:
        raise HTTPException(status_code=400, detail="Send resume_file or resume_text")

    if text.strip() == "":
        raise HTTPException(status_code=422, detail="Resume has not text")

    job = job_description.lower()
    resume = text.lower()
    matched = []
    missing = []
    for s in skills_list:
        if s in job:
            if s in resume:
                matched.append(s)
            else:
                missing.append(s)

    total = len(matched) + len(missing)
    score = 0
    if total > 0:
        score = round(len(matched) / total * 100)

    result = {
        "candidate_name": text.strip().split("\n")[0].replace("Resume of", "").strip(),
                                             "score": score,
                                             "matched_skills": matched,
                                             "missing_skills": missing,
                                             "reasoning": "Found " + str(len(matched)) + " of " + str(total) + " job skills in the resume"
    }

    tokens_in = len(enc.encode(text + job_description))
    tokens_out = len(enc.encode(json.dumps(result)))
    cost = (tokens_in + tokens_out) / 1000000 * 0.10

    result["mode"] = "keyword"
    result["usage"] = {"tokens_in": tokens_in, "tokens_out": tokens_out,
                       "estimated_cost_usd": round(cost, 6)}
    return result