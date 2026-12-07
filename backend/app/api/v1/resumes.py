from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.resume import Resume, ResumeAnalysis
from app.models.user import User
from app.schemas.resume import AnalysisOut, ResumeListItem
from app.services.analysis_service import analyze_resume
from app.services.resume_parser import extract_text, parse_resume

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _get_owned_resume(db: Session, resume_id: int, user: User) -> Resume:
    resume = (
        db.query(Resume)
        .options(joinedload(Resume.analysis))
        .filter(Resume.id == resume_id, Resume.user_id == user.id)
        .first()
    )
    if not resume:
        raise HTTPException(404, "Resume not found.")
    return resume


def _to_out(resume: Resume) -> AnalysisOut:
    analysis = resume.analysis
    if not analysis:
        raise HTTPException(404, "Analysis not found.")
    return AnalysisOut(
        resume_id=resume.id,
        filename=resume.filename,
        target_role=resume.target_role or "Unspecified",
        created_at=analysis.created_at,
        score_improvement=analysis.score_improvement,
        parsed_resume=parse_resume(resume.extracted_text),
        overall_score=analysis.overall_score if analysis.overall_score is not None else analysis.ats_score,
        ats_score=analysis.ats_score,
        role_match_score=analysis.role_match_score or 0,
        skills_coverage_score=analysis.skills_coverage_score or 0,
        ats_friendliness_score=analysis.ats_friendliness_score or analysis.ats_score,
        impact_score=analysis.impact_score or 0,
        clarity_score=analysis.clarity_score or 0,
        skills=analysis.skills or [],
        strengths=analysis.strengths or [],
        weaknesses=analysis.weaknesses or [],
        suggestions=analysis.suggestions or [],
        missing_skills=analysis.missing_skills or [],
        section_feedback=analysis.section_feedback or [],
        top_fixes=analysis.top_fixes or [],
        red_flags=analysis.red_flags or [],
    )


@router.post("", response_model=AnalysisOut, status_code=201)
def upload_resume(
    target_role: str = Form(..., min_length=2, max_length=160),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = file.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File must be under {settings.MAX_UPLOAD_MB} MB.")
    safe_role = " ".join(target_role.split())
    if len(safe_role) < 2:
        raise HTTPException(422, "Target role must contain at least two characters.")
    text = extract_text(file.filename or "", data)
    parsed = parse_resume(text)
    result = analyze_resume(text, safe_role, parsed)

    previous = (
        db.query(ResumeAnalysis)
        .join(Resume, Resume.id == ResumeAnalysis.resume_id)
        .filter(Resume.user_id == user.id, func.lower(Resume.target_role) == safe_role.casefold())
        .order_by(ResumeAnalysis.created_at.desc())
        .first()
    )
    improvement = None
    if previous:
        previous_score = previous.overall_score if previous.overall_score is not None else previous.ats_score
        improvement = result.overall_score - previous_score

    resume = Resume(user_id=user.id, filename=(file.filename or "resume")[:255], target_role=safe_role, extracted_text=text)
    resume.analysis = ResumeAnalysis(
        overall_score=result.overall_score,
        ats_score=result.ats_score,
        role_match_score=result.role_match_score,
        skills_coverage_score=result.skills_coverage_score,
        ats_friendliness_score=result.ats_friendliness_score,
        impact_score=result.impact_score,
        clarity_score=result.clarity_score,
        skills=result.skills,
        strengths=result.strengths,
        weaknesses=result.weaknesses,
        suggestions=result.suggestions,
        missing_skills=[item.model_dump() for item in result.missing_skills],
        section_feedback=[item.model_dump() for item in result.section_feedback],
        top_fixes=result.top_fixes,
        red_flags=result.red_flags,
        score_improvement=improvement,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return _to_out(resume)


@router.get("", response_model=list[ResumeListItem])
def list_resumes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Resume)
        .options(joinedload(Resume.analysis))
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .limit(100)
        .all()
    )
    return [
        ResumeListItem(
            id=row.id,
            filename=row.filename,
            target_role=row.target_role or "Unspecified",
            uploaded_at=row.uploaded_at,
            ats_score=row.analysis.ats_score if row.analysis else None,
            overall_score=(row.analysis.overall_score if row.analysis.overall_score is not None else row.analysis.ats_score) if row.analysis else None,
            score_improvement=row.analysis.score_improvement if row.analysis else None,
        )
        for row in rows
    ]


@router.get("/{resume_id}/analysis", response_model=AnalysisOut)
def get_analysis(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _to_out(_get_owned_resume(db, resume_id, user))


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = _get_owned_resume(db, resume_id, user)
    db.delete(resume)
    db.commit()
