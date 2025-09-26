from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None

class ProjectResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class JobResponse(BaseModel):
    id: int
    project_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class AnalyticsCreate(BaseModel):
    project_id: int
    event_type: str