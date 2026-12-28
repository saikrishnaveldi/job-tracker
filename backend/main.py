import json
from pathlib import Path
from typing import List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import schemas

app = FastAPI(title="Job Application Tracker API")

# Allow Streamlit Cloud (and local dev) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_FILE = Path(__file__).parent / "jobs.json"


# --- Helper functions to read/write JSON ---
def load_jobs() -> list:
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_jobs(jobs: list):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2, default=str)


# --- Health Check ---
@app.get("/")
def root():
    return {"status": "ok", "message": "Job Application Tracker API is running"}


# --- API Endpoints ---
@app.get("/applications", response_model=List[schemas.ApplicationOut])
def get_applications():
    jobs = load_jobs()
    return sorted(jobs, key=lambda x: x["id"], reverse=True)


@app.post("/applications", response_model=schemas.ApplicationOut, status_code=201)
def create_application(app_data: schemas.ApplicationCreate):
    jobs = load_jobs()
    new_id = max((j["id"] for j in jobs), default=0) + 1

    new_job = {"id": new_id, **app_data.model_dump(mode="json")}
    jobs.append(new_job)
    save_jobs(jobs)
    return new_job


@app.patch("/applications/{app_id}", response_model=schemas.ApplicationOut)
def update_application(app_id: int, update: schemas.ApplicationUpdate):
    jobs = load_jobs()
    for job in jobs:
        if job["id"] == app_id:
            job["status"] = update.status
            if update.notes is not None:
                job["notes"] = update.notes
            save_jobs(jobs)
            return job
    raise HTTPException(status_code=404, detail="Application not found")


@app.delete("/applications/{app_id}", status_code=204)
def delete_application(app_id: int):
    jobs = load_jobs()
    updated_jobs = [j for j in jobs if j["id"] != app_id]
    if len(updated_jobs) == len(jobs):
        raise HTTPException(status_code=404, detail="Application not found")
    save_jobs(updated_jobs)