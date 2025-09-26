from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .database import get_db, Project, Asset, Job, Analytics, Base, engine
from .schemas import ProjectCreate, ProjectResponse, JobResponse, AnalyticsCreate
from .aws_services import aws_services
import json
import uuid

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Playable Ads API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/projects", response_model=ProjectResponse)
def create_project(project: ProjectCreate, db: Session = Depends(get_db)):
    db_project = Project(title=project.title, description=project.description)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

@app.post("/projects/{project_id}/assets")
def upload_asset(project_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    file_content = file.file.read()
    key = f"assets/{project_id}/{uuid.uuid4()}_{file.filename}"
    s3_path = aws_services.upload_to_s3(file_content, key)
    
    db_asset = Asset(project_id=project_id, filename=file.filename, s3_path=s3_path)
    db.add(db_asset)
    db.commit()
    
    return {"message": "Asset uploaded", "s3_path": s3_path}

@app.get("/jobs/{job_id}", response_model=JobResponse)
def get_job_status(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.post("/projects/{project_id}/render")
def render_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    assets = db.query(Asset).filter(Asset.project_id == project_id).all()
    asset_paths = [asset.s3_path for asset in assets]
    
    job = Job(project_id=project_id, status="pending")
    db.add(job)
    db.commit()
    db.refresh(job)
    
    message = json.dumps({
        "job_id": job.id,
        "project_id": project_id,
        "asset_paths": asset_paths
    })
    
    aws_services.send_sqs_message(message)
    
    return {"job_id": job.id, "status": "queued"}

@app.post("/analytics")
def log_analytics(analytics: AnalyticsCreate, db: Session = Depends(get_db)):
    db_analytics = Analytics(project_id=analytics.project_id, event_type=analytics.event_type)
    db.add(db_analytics)
    db.commit()
    return {"message": "Event logged"}