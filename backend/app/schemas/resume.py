from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ContactInfo(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class ParsedResume(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class MissingSkill(BaseModel):
    skill: str
    importance: int = Field(ge=1, le=5)


class SectionFeedback(BaseModel):
    section: str
    before: str
    suggested_rewrite: str
    note: str


class AnalysisResult(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    ats_score: int = Field(ge=0, le=100)
    role_match_score: int = Field(ge=0, le=100)
    skills_coverage_score: int = Field(ge=0, le=100)
    ats_friendliness_score: int = Field(ge=0, le=100)
    impact_score: int = Field(ge=0, le=100)
    clarity_score: int = Field(ge=0, le=100)
    skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    missing_skills: list[MissingSkill] = Field(default_factory=list)
    section_feedback: list[SectionFeedback] = Field(default_factory=list)
    top_fixes: list[str] = Field(default_factory=list, max_length=5)
    red_flags: list[str] = Field(default_factory=list)


class AnalysisOut(AnalysisResult):
    model_config = ConfigDict(from_attributes=True)
    resume_id: int
    filename: str
    target_role: str
    created_at: datetime
    score_improvement: int | None = None
    parsed_resume: ParsedResume


class ResumeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    target_role: str
    uploaded_at: datetime
    ats_score: int | None = None
    overall_score: int | None = None
    score_improvement: int | None = None


class MarketSkill(BaseModel):
    skill: str
    demand_rank: int


class MarketInsight(BaseModel):
    role: str
    region: str
    source: str
    estimated: bool
    last_updated: datetime
    open_positions: int
    trend: str
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str
    top_locations: list[str]
    most_requested_skills: list[MarketSkill]
    top_companies: list[str] = Field(default_factory=list)
    companies_note: str
    entry_share: int | None = None
    senior_share: int | None = None
