from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoadmapCreate(BaseModel):
    target_role: str = Field(min_length=2, max_length=160)
    field: str = Field(min_length=2, max_length=100)
    experience_level: str = Field(min_length=2, max_length=40)
    duration_days: int = Field(ge=7, le=90)
    daily_study_minutes: int = Field(ge=15, le=600)

    @field_validator("target_role", "field", "experience_level")
    @classmethod
    def trim_nonempty(cls, value: str) -> str:
        result = " ".join(value.split())
        if len(result) < 2:
            raise ValueError("Value must contain at least two non-space characters")
        return result


class RoadmapDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    day_number: int
    scheduled_for: date
    goal: str
    topics: list[str]
    resources: list[str]
    practice_task: str
    mini_quiz: list[str]
    interview_questions: list[str]
    completed: bool
    completed_at: datetime | None


class RoadmapOut(BaseModel):
    id: int
    target_role: str
    field: str
    experience_level: str
    duration_days: int
    daily_study_minutes: int
    status: str
    completed_days: int
    progress_percent: int
    days: list[RoadmapDayOut]


class RoadmapDayUpdate(BaseModel):
    completed: bool


class TodayOut(BaseModel):
    roadmap_id: int | None
    target_role: str | None
    completed_days: int = 0
    total_days: int = 0
    progress_percent: int = 0
    streak: int = 0
    next_action: str
    day: RoadmapDayOut | None = None
