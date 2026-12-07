from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CodingProblemOut(BaseModel):
    id: int
    slug: str
    title: str
    statement: str
    topic: str
    difficulty: str
    kind: str
    supported_languages: list[str]
    constraints: str


class PublicTestOut(BaseModel):
    input: str
    expected_output: str


class CodingProblemDetail(CodingProblemOut):
    public_tests: list[PublicTestOut]
    hints_available: int


class CodingRunRequest(BaseModel):
    language: Literal["python", "javascript", "java", "cpp", "sql"]
    source: str = Field(min_length=1, max_length=50000)


class CodingAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=12000)


class CodingHintOut(BaseModel):
    level: int
    hint: str


class CodingResultOut(BaseModel):
    test_index: int
    hidden: bool
    passed: bool
    runtime_ms: int | None
    actual_output: str | None
    expected_output: str | None
    error_type: str | None


class CodingSubmissionOut(BaseModel):
    id: int
    problem_id: int
    problem_title: str
    language: str
    submission_type: str
    status: str
    execution_message: str
    passed_count: int
    total_count: int
    runtime_ms: int | None
    memory_mb: float | None
    review_correctness: str
    review_complexity: str
    review_style: str
    review_edge_cases: str
    review_approach: str
    created_at: datetime
    results: list[CodingResultOut]


class CodingSolutionOut(BaseModel):
    problem_id: int
    solution: str
    complexity_time: str
    complexity_space: str

