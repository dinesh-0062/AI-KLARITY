from pydantic import BaseModel, ConfigDict, Field, field_validator

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str | None
    name: str | None
    field: str | None = None
    target_role: str | None = None
    experience_level: str | None = None
    preferred_language: str = "English"
    daily_study_minutes: int = 60
    onboarding_completed: bool = False


class ProfileUpdate(BaseModel):
    field: str = Field(min_length=2, max_length=100)
    target_role: str = Field(min_length=2, max_length=160)
    experience_level: str = Field(min_length=2, max_length=40)
    preferred_language: str = Field(default="English", min_length=2, max_length=20)
    daily_study_minutes: int = Field(ge=15, le=600)
    onboarding_completed: bool = False

    @field_validator("field", "target_role", "experience_level", "preferred_language")
    @classmethod
    def trim_nonempty(cls, value: str) -> str:
        result = " ".join(value.split())
        if len(result) < 2:
            raise ValueError("Value must contain at least two non-space characters")
        return result
