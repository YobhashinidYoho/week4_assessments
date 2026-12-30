import os, json, time, uuid, logging
import pymupdf, tiktoken
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, HTTPException

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

app = FastAPI(title="AI Resume Analyzer")
enc = tiktoken.get_encoding("cl100k_base")

skills_list = ["python", "django", "sql", "git", "excel", "power bi", "statistics", "docker", "java", "html"]
max_size = 2 * 1024 * 1024
max_tokens = 300
llm_timeout = 10
max_tries = 2

def fake_llm(text):
    if "simulate_timeout" in text:
        raise TimeoutError("LLM took too long")
    if "simulate_ratelimit" in text:
        raise Exception("429 rate limit")
    if "simulate_badjson" in text:
        return "this is not json"
    return '{"ok": true}'

def call_llm_with_retry(text, rid):
    for attempt in range(1, max_tries + 1):
        try:
            reply = fake_llm(text)
            json.loads(reply)
            return
        except json.JSONDecodeError:
            logging.info("[%s] attempt %s: invalid JSON from LLM", rid, attempt)
            error_code = 502
            message = "The AI gave a bad reply. Please try again."
        except TimeoutError:
            logging.info("[%s] attempt %s: LLM timeout", rid, attempt)
            error_code = 503
            message = "The AI is taking too long. Please try again."
        except Exception:
            logging.info("[%s] attempt %s: LLM rate limit or error", rid, attempt)
            error_code = 503
            message = "The AI is busy right now. Please try again later."
        time.sleep(0.5)
    raise HTTPException(status_code=error_code, detail = message + " (request id: " + rid + ") ")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze")
def analyze(job_description: str = Form(...),
                  resume_text: str = Form(None),
                  resume_file: UploadFile = File(None)):

    rid = str(uuid.uuid4())[:8]
    logging.info("[%s] request received", rid)

    if resume_file:
            name = resume_file.filename.lower()
            if not (name.endswith(".pdf") or name.endswith(".txt")):
                logging.info("[%s] rejected: wrong file type", rid)
                raise HTTPException(status_code=415, detail="Only pdf or txt file are allowed")
            data = resume_file.file.read()
            if len(data) > max_size:
                logging.info("[%s] rejected: file too big", rid)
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
            logging.info("[%s] rejected: no resume", rid)
            raise HTTPException(status_code=400, detail="Send resume_file or resume_text")
    
    if text.strip() == "":
            raise HTTPException(status_code=422, detail="Resume has not text")

    tokens_in = len(enc.encode(text + job_description))
    if tokens_in > max_tokens:
         logging.info("[%s] rejected: %s tokens (limit %s)", rid, tokens_in, max_tokens)
         raise HTTPException(status_code=413, detail="Resume is too long (limit " + str(max_tokens) + " tokens)")

    call_llm_with_retry(text, rid)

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
    
    tokens_out = len(enc.encode(json.dumps(result)))
    cost = (tokens_in + tokens_out) / 1000000 * 0.10
    
    result["mode"] = "keyword"
    result["request_id"] = rid
    result["usage"] = {"tokens_in": tokens_in, "tokens_out": tokens_out,
                           "estimated_cost_usd": round(cost, 6)}
    logging.info("[%s] done, score %s", rid, score)
    return result