from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models.coding import CodingProblem, CodingSubmission, CodingSubmissionResult
from app.models.user import User

IT_ROLE_TERMS = ("software", "developer", "programmer", "devops", "data engineer", "data analyst", "data scientist", "analytics engineer", "qa engineer", "qa tester", "qa automation", "quality assurance", "test automation", "machine learning", "web developer", "it support")


def is_it_user(user: User) -> bool:
    role = (user.target_role or "").casefold()
    return any(term in role for term in IT_ROLE_TERMS)


def require_it(user: User):
    if not is_it_user(user):
        raise HTTPException(403, "Coding practice is available for IT and software related target roles.")


def owned_problem(db: Session, problem_id: int) -> CodingProblem:
    problem = db.query(CodingProblem).options(joinedload(CodingProblem.tests), joinedload(CodingProblem.languages)).filter_by(id=problem_id, active=True).first()
    if not problem:
        raise HTTPException(404, "Coding problem not found.")
    return problem


def problem_out(problem: CodingProblem, include_tests: bool = True):
    return {
        "id": problem.id, "slug": problem.slug, "title": problem.title, "statement": problem.statement,
        "topic": problem.topic, "difficulty": problem.difficulty, "kind": problem.kind,
        "supported_languages": [item.language for item in problem.languages],
        "constraints": problem.constraints_text,
        **({"public_tests": [{"input": case.input_data, "expected_output": case.expected_output} for case in problem.tests if not case.hidden], "hints_available": 3} if include_tests else {}),
    }


def _review(problem: CodingProblem, source: str, passed: int, total: int):
    keywords = [word.strip().casefold() for word in problem.review_keywords.split(",") if word.strip()]
    found = [word for word in keywords if word in source.casefold()]
    coverage = len(found)
    correctness = f"{passed}/{total} supplied test cases passed. This mock check confirms only input/output behavior for these cases; it does not prove correctness for all inputs."
    complexity = f"Expected approach: {problem.complexity_time} time and {problem.complexity_space} auxiliary space. This static estimate was not inferred from or verified against your code."
    style = f"Source is within the size limit; a simple keyword scan found {coverage}/{len(keywords)} problem terms. This is not a code-style analysis." if len(source) <= 50000 else "Source exceeds the configured size limit."
    edge = "Review boundary, empty, duplicate, and maximum-size inputs relevant to this problem." if passed < total else "Add further boundary and maximum-size cases; the supplied test set is not exhaustive."
    approach = problem.solution_text
    return correctness, complexity, style, edge, approach, coverage


def submission_out(submission: CodingSubmission):
    return {
        "id": submission.id, "problem_id": submission.problem_id, "problem_title": submission.problem.title,
        "language": submission.language, "submission_type": submission.submission_type, "status": submission.status,
        "execution_message": submission.execution_message,
        "passed_count": submission.passed_count, "total_count": submission.total_count,
        "runtime_ms": submission.runtime_ms, "memory_mb": submission.memory_mb,
        "review_correctness": submission.review_correctness, "review_complexity": submission.review_complexity,
        "review_style": submission.review_style, "review_edge_cases": submission.review_edge_cases,
        "review_approach": submission.review_approach, "created_at": submission.created_at,
        "results": [{"test_index": result.test_index, "hidden": result.hidden, "passed": result.passed,
            "runtime_ms": result.runtime_ms, "actual_output": result.actual_output,
            "expected_output": result.expected_output, "error_type": result.error_type} for result in submission.results],
    }


def save_submission(db: Session, user_id: int, problem: CodingProblem, language: str, source: str, submission_type: str, result: dict):
    cases = result.get("cases", [])
    passed = int(result.get("passed", 0)); total = int(result.get("total", len(cases)))
    review = _review(problem, source, passed, total)
    row = CodingSubmission(user_id=user_id, problem_id=problem.id, language=language, submission_type=submission_type,
        source_text=source, status=result.get("status", "runner_error"), execution_message=str(result.get("message", ""))[:2000], passed_count=passed, total_count=total,
        runtime_ms=result.get("runtime_ms"), memory_mb=result.get("memory_mb"), review_correctness=review[0],
        review_complexity=review[1], review_style=review[2], review_edge_cases=review[3], review_approach=review[4])
    row.results = [CodingSubmissionResult(test_index=case["index"], hidden=case["hidden"], passed=case["passed"],
        runtime_ms=case.get("runtime_ms"), actual_output=None if case["hidden"] else case.get("actual_output"),
        expected_output=None if case["hidden"] else case.get("expected_output"), error_type=case.get("error_type")) for case in cases]
    db.add(row); db.commit(); db.refresh(row)
    return db.query(CodingSubmission).options(joinedload(CodingSubmission.problem), joinedload(CodingSubmission.results)).filter_by(id=row.id).first()


def get_submission(db: Session, user_id: int, submission_id: int):
    row = db.query(CodingSubmission).options(joinedload(CodingSubmission.problem), joinedload(CodingSubmission.results)).filter_by(id=submission_id, user_id=user_id).first()
    if not row:
        raise HTTPException(404, "Coding submission not found.")
    return row
