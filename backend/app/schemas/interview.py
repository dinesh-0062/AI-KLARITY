from datetime import datetime
from pydantic import BaseModel, Field
from typing import Literal

class InterviewCreate(BaseModel):
    role: str = Field(min_length=2, max_length=160)
    level: str = "Intermediate"
    interview_type: str = "mixed"
    duration_minutes: int = Field(default=15, ge=5, le=60)
    difficulty: str = "medium"
    persona: str = "neutral"
    mode: Literal["text", "voice"] = "text"

class AnswerCreate(BaseModel):
    turn_id: int
    answer: str = Field(max_length=12000)

class VoiceMetricsOut(BaseModel):
    words_per_minute: int
    filler_count: int
    pause_count: int
    average_pause_ms: int
    volume_consistency: int | None
    clarity_estimate: int
    confidence_estimate: int
    duration_seconds: int
    audio_consent: bool
    audio_retention_days: int | None
    audio_expires_at: datetime | None
    audio_deleted_at: datetime | None
    class Config: from_attributes = True

class TurnOut(BaseModel):
    id: int
    turn_number: int
    question_number: int
    stage: str
    question: str
    answer: str | None
    status: str
    is_scored: bool
    relevance_score: int | None
    structure_score: int | None
    depth_score: int | None
    communication_score: int | None
    role_fit_score: int | None
    overall_score: int | None
    score_explanation: str | None
    feedback: str | None
    better_answer: str | None
    voice_metrics: VoiceMetricsOut | None = None
    class Config: from_attributes = True

class VoiceMetricsCreate(BaseModel):
    words_per_minute: int = Field(ge=0, le=600)
    filler_count: int = Field(ge=0, le=200)
    pause_count: int = Field(ge=0, le=300)
    average_pause_ms: int = Field(ge=0, le=30000)
    volume_consistency: int | None = Field(default=None, ge=0, le=100)
    clarity_estimate: int = Field(ge=0, le=10)
    confidence_estimate: int = Field(ge=0, le=10)
    duration_seconds: int = Field(ge=1, le=600)

class ReportOut(BaseModel):
    id: int
    session_id: int
    role: str
    overall_rating: int
    overall_explanation: str
    strengths: list[str]
    weaknesses: list[str]
    improvement_plan: list[str]
    comparison: str
    turns: list[TurnOut]
    class Config: from_attributes = True

class SessionOut(BaseModel):
    id: int
    role: str
    level: str
    interview_type: str
    duration_minutes: int
    difficulty: str
    persona: str
    mode: str
    status: str
    main_question_count: int
    main_questions_asked: int
    follow_up_count: int
    turns: list[TurnOut]
    class Config: from_attributes = True
