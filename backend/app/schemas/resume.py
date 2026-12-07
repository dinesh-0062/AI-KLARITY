from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AnalysisResult(BaseModel):
    """LLM ka output isi shape mein validate hota hai."""
    ats_score: int = Field(ge=0, le=100)
    skills: list[str] = []
    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []


class AnalysisOut(AnalysisResult):
    model_config = ConfigDict(from_attributes=True)
    resume_id: int
    filename: str
    created_at: datetime


class ResumeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    uploaded_at: datetime
    ats_score: int | None = None