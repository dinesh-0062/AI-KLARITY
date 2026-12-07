from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.coding import CodingProblem, CodingSubmission
from app.models.interview import InterviewReport, InterviewSession, InterviewTurn, VoiceMetrics
from app.models.resume import Resume, ResumeAnalysis
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("")
def dashboard_analytics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Return only aggregate progress for the authenticated user."""
    resumes = (
        db.query(ResumeAnalysis.overall_score, ResumeAnalysis.created_at)
        .join(Resume, Resume.id == ResumeAnalysis.resume_id)
        .filter(Resume.user_id == user.id)
        .order_by(ResumeAnalysis.created_at.asc())
        .all()
    )
    reports = db.query(InterviewReport).filter_by(user_id=user.id).all()
    submissions = db.query(CodingSubmission).filter_by(user_id=user.id).all()
    scored_turns = (
        db.query(InterviewTurn.overall_score, InterviewTurn.created_at)
        .join(InterviewSession, InterviewSession.id == InterviewTurn.session_id)
        .filter(InterviewSession.user_id == user.id, InterviewTurn.is_scored.is_(True), InterviewTurn.status == "answered")
        .all()
    )
    voice = db.query(VoiceMetrics).filter_by(user_id=user.id).all()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)

    def daily_series(rows, value_fn):
        values = {}
        for row in rows:
            created = row.created_at
            if created and created.replace(tzinfo=created.tzinfo or timezone.utc) >= cutoff:
                key = created.date().isoformat()
                values.setdefault(key, []).append(value_fn(row))
        return [{"date": key, "value": round(sum(items) / len(items), 1)} for key, items in sorted(values.items())]

    resume_scores = [r.overall_score for r in resumes if r.overall_score is not None]
    interview_scores = [t.overall_score for t in scored_turns if t.overall_score is not None]
    coding_done = [s for s in submissions if s.submission_type in ("submit", "answer")]
    accepted = sum(1 for s in coding_done if s.status == "accepted")
    voice_fillers = round(sum(v.filler_count for v in voice) / len(voice), 1) if voice else None
    voice_pace = round(sum(v.words_per_minute for v in voice) / len(voice), 1) if voice else None

    components = []
    if resume_scores:
        components.append(sum(resume_scores) / len(resume_scores))
    if interview_scores:
        components.append(sum(interview_scores) * 10 / len(interview_scores))
    if coding_done:
        components.append(accepted * 100 / len(coding_done))

    topic_rows = (
        db.query(CodingProblem.topic, func.count(CodingSubmission.id))
        .join(CodingSubmission, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.user_id == user.id, CodingSubmission.submission_type.in_(["submit", "answer"]))
        .group_by(CodingProblem.topic)
        .order_by(func.count(CodingSubmission.id).desc())
        .limit(5)
        .all()
    )
    active_dates = {
        item.created_at.date()
        for item in [*resumes, *scored_turns, *submissions]
        if item.created_at
    }
    streak_days = 0
    streak_cursor = now.date()
    if streak_cursor - timedelta(days=1) not in active_dates:
        streak_cursor = now.date()
    elif streak_cursor not in active_dates:
        streak_cursor -= timedelta(days=1)
    while streak_cursor in active_dates:
        streak_days += 1
        streak_cursor -= timedelta(days=1)
    next_action = "Upload a resume" if not resumes else "Complete a mock interview" if not reports else "Practice a coding problem"

    return {
        "readiness_score": round(sum(components) / len(components)) if components else None,
        "readiness_basis": "Simple average of available resume, interview, and coding percentages; not a hiring prediction." if components else None,
        "resume": {"latest_score": resume_scores[-1] if resume_scores else None, "trend": daily_series(resumes, lambda r: r.overall_score or 0), "count": len(resumes)},
        "interview": {"sessions": len(reports), "average_score": round(sum(r.overall_rating for r in reports) / len(reports), 1) if reports else None, "trend": daily_series(scored_turns, lambda r: r.overall_score or 0)},
        "coding": {"submissions": len(coding_done), "accepted": accepted, "topic_attempts": [{"topic": topic, "attempts": count} for topic, count in topic_rows]},
        "voice": {"average_fillers": voice_fillers, "average_words_per_minute": voice_pace, "samples": len(voice)},
        "streak_days": streak_days,
        "next_action": next_action,
        "weekly_summary": {"resume_analyses": sum(1 for r in resumes if r.created_at and r.created_at.replace(tzinfo=r.created_at.tzinfo or timezone.utc) >= now - timedelta(days=7)), "interview_answers": sum(1 for t in scored_turns if t.created_at and t.created_at.replace(tzinfo=t.created_at.tzinfo or timezone.utc) >= now - timedelta(days=7)), "coding_submissions": sum(1 for s in coding_done if s.created_at and s.created_at.replace(tzinfo=s.created_at.tzinfo or timezone.utc) >= now - timedelta(days=7))},
        "has_activity": bool(resumes or reports or submissions or voice),
    }
