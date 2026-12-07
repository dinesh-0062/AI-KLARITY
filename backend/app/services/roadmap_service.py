from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.resume import Resume, ResumeAnalysis
from app.models.roadmap import Roadmap, RoadmapDay
from app.schemas.roadmap import RoadmapCreate, RoadmapDayOut, RoadmapOut, TodayOut
from app.services.market_service import get_market_insight


FIELD_TOPICS = {
    "technology": ["Role fundamentals", "Tools and workflow", "Problem solving", "Quality and reliability"],
    "finance": ["Financial statements", "Forecasting and models", "Controls and compliance", "Business communication"],
    "hr": ["Recruiting workflows", "Employee relations", "People operations", "HR metrics and privacy"],
    "marketing": ["Audience and positioning", "Campaign planning", "Measurement and analytics", "Content strategy"],
    "design": ["User research", "Interaction design", "Design critique", "Accessibility and handoff"],
    "sales": ["Discovery and qualification", "Product value", "Objection handling", "Pipeline discipline"],
    "healthcare": ["Patient-centered practice", "Clinical documentation", "Safety and escalation", "Care coordination"],
    "operations": ["Process mapping", "Service quality", "Capacity and planning", "Operational metrics"],
}


def _split_lines(value: str | None) -> list[str]:
    return [line for line in (value or "").split("\n") if line]


def _field_topics(field: str) -> list[str]:
    value = field.casefold()
    return next((topics for key, topics in FIELD_TOPICS.items() if key in value),
                ["Role fundamentals", "Communication", "Problem solving", "Quality and metrics"])


def _priority_topics(db: Session, user_id: int, request: RoadmapCreate) -> list[str]:
    analysis = (
        db.query(ResumeAnalysis)
        .join(Resume, Resume.id == ResumeAnalysis.resume_id)
        .filter(Resume.user_id == user_id, func.lower(Resume.target_role) == " ".join(request.target_role.split()).casefold())
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    resume_gaps = []
    if analysis and analysis.missing_skills:
        resume_gaps = [item.get("skill") for item in analysis.missing_skills if isinstance(item, dict) and item.get("skill")]
    try:
        market = get_market_insight(db, request.target_role, "Global")
        demand_topics = [item.skill for item in market.most_requested_skills]
    except Exception:
        demand_topics = []
    merged = resume_gaps + demand_topics + _field_topics(request.field)
    return list(dict.fromkeys(topic.strip() for topic in merged if topic.strip()))[:12]


def _build_day(day_number: int, when: date, role: str, field: str, level: str, topics: list[str], total_days: int, minutes: int) -> RoadmapDay:
    topic = topics[(day_number - 1) % len(topics)]
    is_revision = day_number > 1 and day_number % 6 == 0 and day_number < total_days
    is_mock_day = day_number % 7 == 0 or day_number == total_days
    is_final_sprint = day_number > total_days - 7
    if is_revision:
        goal = f"{'Final sprint · ' if is_final_sprint else ''}Review and strengthen earlier {field} preparation"
        practice = "Revisit two earlier topics and write down what changed in your understanding."
    elif is_mock_day:
        goal = f"{'Final sprint · ' if is_final_sprint else ''}Mock interview practice: explain {topic} for a {role} opportunity"
        practice = "Answer the question set below aloud or in writing, then note one specific improvement."
    elif is_final_sprint:
        goal = f"Final sprint: connect your strongest skills to the {role} role"
        practice = f"Complete a {minutes}-minute role-preparation sprint: review one priority topic, produce one work sample, and explain your decisions. Use only experience you can verify."
    else:
        goal = f"Build {level.lower()} confidence in {topic}"
        practice = f"Spend {minutes} minutes applying {topic} to a realistic {field} work scenario; record assumptions and a result you can support."
    quiz = [
        f"What are the key concepts in {topic}?",
        f"How would you apply {topic} in a {role} situation?",
        "What evidence would show that your approach worked?",
    ]
    interview_questions = [
        f"Explain how you would approach {topic} in a {role} role.",
        f"Describe a real example where you used or learned {topic}. What did you do and what happened?",
    ]
    resources = [
        f"Review official documentation, professional standards, or a trusted reference for {topic}.",
        f"Write a short personal summary of how {topic} applies to {role}; no external link is assumed.",
    ]
    return RoadmapDay(
        day_number=day_number,
        scheduled_for=when,
        goal=goal,
        topics_text="\n".join([topic, "Communication and reflection"]),
        resources_text="\n".join(resources),
        practice_task=practice,
        mini_quiz_text="\n".join(quiz),
        interview_questions_text="\n".join(interview_questions),
    )


def generate_roadmap(db: Session, user_id: int, request: RoadmapCreate) -> RoadmapOut:
    role = " ".join(request.target_role.split())
    field = " ".join(request.field.split())
    topics = _priority_topics(db, user_id, request)
    today = date.today()
    roadmap = Roadmap(
        user_id=user_id, target_role=role, field=field,
        experience_level=request.experience_level.strip(), duration_days=request.duration_days,
        daily_study_minutes=request.daily_study_minutes, start_date=today,
        status="active",
    )
    roadmap.days = [
        _build_day(index, today + timedelta(days=index - 1), role, field, request.experience_level,
                   topics, request.duration_days, request.daily_study_minutes)
        for index in range(1, request.duration_days + 1)
    ]
    db.add(roadmap)
    db.commit()
    return _to_out(_load_roadmap(db, roadmap.id, user_id))


def _load_roadmap(db: Session, roadmap_id: int, user_id: int) -> Roadmap:
    roadmap = (
        db.query(Roadmap).options(joinedload(Roadmap.days))
        .filter(Roadmap.id == roadmap_id, Roadmap.user_id == user_id).first()
    )
    if roadmap is None:
        raise HTTPException(404, "Roadmap not found.")
    return roadmap


def _day_out(day: RoadmapDay) -> RoadmapDayOut:
    return RoadmapDayOut(
        id=day.id, day_number=day.day_number, scheduled_for=day.scheduled_for,
        goal=day.goal, topics=_split_lines(day.topics_text), resources=_split_lines(day.resources_text),
        practice_task=day.practice_task, mini_quiz=_split_lines(day.mini_quiz_text),
        interview_questions=_split_lines(day.interview_questions_text),
        completed=day.completed, completed_at=day.completed_at,
    )


def _to_out(roadmap: Roadmap) -> RoadmapOut:
    days = [_day_out(day) for day in sorted(roadmap.days, key=lambda item: (item.scheduled_for, item.day_number))]
    completed = sum(day.completed for day in days)
    return RoadmapOut(
        id=roadmap.id, target_role=roadmap.target_role, field=roadmap.field,
        experience_level=roadmap.experience_level, duration_days=roadmap.duration_days,
        daily_study_minutes=roadmap.daily_study_minutes, status=roadmap.status,
        completed_days=completed, progress_percent=round(completed * 100 / max(1, len(days))), days=days,
    )


def list_roadmaps(db: Session, user_id: int) -> list[RoadmapOut]:
    rows = db.query(Roadmap).options(joinedload(Roadmap.days)).filter(Roadmap.user_id == user_id).order_by(Roadmap.created_at.desc()).limit(50).all()
    return [_to_out(row) for row in rows]


def get_roadmap(db: Session, user_id: int, roadmap_id: int) -> RoadmapOut:
    return _to_out(_load_roadmap(db, roadmap_id, user_id))


def _rebalance(roadmap: Roadmap, today: date) -> int:
    missed = sorted((day for day in roadmap.days if not day.completed and day.scheduled_for < today),
                    key=lambda day: (day.scheduled_for, day.day_number))
    if not missed:
        return 0
    cursor = max(today, max(day.scheduled_for for day in roadmap.days))
    for day in missed:
        cursor += timedelta(days=1)
        day.scheduled_for = cursor
    roadmap.updated_at = datetime.now(timezone.utc)
    return len(missed)


def rebalance_roadmap(db: Session, user_id: int, roadmap_id: int) -> RoadmapOut:
    roadmap = _load_roadmap(db, roadmap_id, user_id)
    _rebalance(roadmap, date.today())
    db.commit()
    return _to_out(_load_roadmap(db, roadmap_id, user_id))


def update_day(db: Session, user_id: int, roadmap_id: int, day_number: int, completed: bool) -> RoadmapOut:
    roadmap = _load_roadmap(db, roadmap_id, user_id)
    day = next((item for item in roadmap.days if item.day_number == day_number), None)
    if day is None:
        raise HTTPException(404, "Roadmap day not found.")
    day.completed = completed
    day.completed_at = datetime.now(timezone.utc) if completed else None
    roadmap.status = "completed" if all(item.completed for item in roadmap.days) else "active"
    db.commit()
    return _to_out(_load_roadmap(db, roadmap_id, user_id))


def get_today(db: Session, user_id: int) -> TodayOut:
    roadmap = (
        db.query(Roadmap).options(joinedload(Roadmap.days))
        .filter(Roadmap.user_id == user_id, Roadmap.status == "active")
        .order_by(Roadmap.created_at.desc()).first()
    )
    if roadmap is None:
        completed_plan = (db.query(Roadmap).options(joinedload(Roadmap.days))
                          .filter(Roadmap.user_id == user_id).order_by(Roadmap.created_at.desc()).first())
        if completed_plan:
            completed_count = sum(day.completed for day in completed_plan.days)
            return TodayOut(roadmap_id=completed_plan.id, target_role=completed_plan.target_role,
                            completed_days=completed_count, total_days=len(completed_plan.days),
                            progress_percent=round(completed_count * 100 / max(1, len(completed_plan.days))),
                            streak=_streak(completed_plan.days),
                            next_action="Your current roadmap is complete. Review your progress or create another plan.")
        return TodayOut(roadmap_id=None, target_role=None, next_action="Start onboarding to create your first preparation roadmap.")
    _rebalance(roadmap, date.today())
    unfinished = sorted((day for day in roadmap.days if not day.completed), key=lambda day: (day.scheduled_for, day.day_number))
    if not unfinished:
        roadmap.status = "completed"
        db.commit()
        completed_count = len(roadmap.days)
        return TodayOut(roadmap_id=roadmap.id, target_role=roadmap.target_role, completed_days=completed_count,
                        total_days=len(roadmap.days), progress_percent=100, streak=_streak(roadmap.days),
                        next_action="Your roadmap is complete. Review your progress and choose what to practice next.")
    current = unfinished[0]
    db.commit()
    return TodayOut(
        roadmap_id=roadmap.id, target_role=roadmap.target_role,
        completed_days=sum(day.completed for day in roadmap.days), total_days=len(roadmap.days),
        progress_percent=round(sum(day.completed for day in roadmap.days) * 100 / max(1, len(roadmap.days))),
        streak=_streak(roadmap.days), next_action=current.goal, day=_day_out(current),
    )


def _streak(days: list[RoadmapDay]) -> int:
    completed_dates = set()
    for day in days:
        if day.completed and day.completed_at:
            stamp = day.completed_at
            completed_dates.add(stamp.date())
    cursor = date.today() if date.today() in completed_dates else date.today() - timedelta(days=1)
    count = 0
    while cursor in completed_dates:
        count += 1
        cursor -= timedelta(days=1)
    return count
