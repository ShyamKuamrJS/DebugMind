import os
import shutil
from datetime import datetime

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse

from app.models import get_analysis, init_db, list_failures
from app.reporter import REPORTS_DIR, generate_reports

UPLOADS_DIR = "uploads"

app = FastAPI(
    title="DebugMind API",
    description="AI Software Failure Investigator",
    version="0.1.0",
)

init_db()  # make sure the database tables exist when the server starts


@app.get("/")
def health():
    """Check that the server is running."""
    return {"status": "ok", "app": "DebugMind"}


@app.post("/upload")
def upload_log(file: UploadFile):
    """Upload a log file, analyze it, and return the failures found."""
    if not file.filename.endswith((".log", ".txt")):
        raise HTTPException(status_code=400, detail="Please upload a .log or .txt file")

    # 1. Save the uploaded file with a timestamp so names never clash
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(UPLOADS_DIR, f"{stamp}_{file.filename}")
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # 2. Run the whole DebugMind pipeline on it
    results = generate_reports(path)

    # 3. Send back a clean summary (not every internal detail)
    failures = []
    for g, a in results:
        failures.append({
            "id": g["fingerprint"],
            "service": g["service"],
            "level": g["level"],
            "pattern": g["pattern"],
            "count_in_this_file": g["count"],
            "category": a["category"],
            "root_cause": a["root_cause"],
            "prevention": a["prevention"],
            "confidence": a["confidence"],
            "analyzed_by": a["source"],
        })

    return {
        "file": file.filename,
        "unique_failures": len(failures),
        "total_errors": sum(f["count_in_this_file"] for f in failures),
        "failures": failures,
    }


@app.get("/failures")
def get_all_failures():
    """Every failure DebugMind has ever seen, most frequent first."""
    return list_failures()


@app.get("/failures/{failure_id}")
def get_one_failure(failure_id: str):
    """Full details and analysis for one failure."""
    match = [f for f in list_failures() if f["fingerprint"] == failure_id]
    if not match:
        raise HTTPException(status_code=404, detail="Failure not found")
    return {"failure": match[0], "analysis": get_analysis(failure_id)}


@app.get("/reports/{failure_id}", response_class=PlainTextResponse)
def get_report(failure_id: str):
    """The Markdown incident report for one failure."""
    path = os.path.join(REPORTS_DIR, f"{failure_id}.md")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Report not found")
    with open(path, encoding="utf-8") as f:
        return f.read()