from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload
from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.resume import Resume, ResumeAnalysis
from app.models.user import User
from app.schemas.resume import AnalysisOut, ResumeListItem
from app.services.analysis_service import analyze_resume
from app.services.resume_parser import extract_text

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _get_owned_resume(db: Session, resume_id: int, user: User) -> Resume:
    resume = (
        db.query(Resume)
        .options(joinedload(Resume.analysis))
        .filter(Resume.id == resume_id, Resume.user_id == user.id)
        .first()
    )
    if not resume:  # dusre user ka resume bhi 404 dega, existence leak nahi hoti
        raise HTTPException(404, "Resume not found.")
    return resume


def _to_out(resume: Resume) -> AnalysisOut:
    a = resume.analysis
    return AnalysisOut(
        resume_id=resume.id,
        filename=resume.filename,
        created_at=a.created_at,
        ats_score=a.ats_score,
        skills=a.skills,
        strengths=a.strengths,
        weaknesses=a.weaknesses,
        suggestions=a.suggestions,
    )


@router.post("", response_model=AnalysisOut, status_code=201)
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = file.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File must be under {settings.MAX_UPLOAD_MB} MB.")

    text = extract_text(file.filename or "", data)
    result = analyze_resume(text)  # pehle analysis, taaki fail hone par DB mein kachra na bache

    resume = Resume(user_id=user.id, filename=(file.filename or "resume")[:255], extracted_text=text)
    resume.analysis = ResumeAnalysis(
        ats_score=result.ats_score,
        skills=result.skills,
        strengths=result.strengths,
        weaknesses=result.weaknesses,
        suggestions=result.suggestions,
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
        .all()
    )
    return [
        ResumeListItem(
            id=r.id,
            filename=r.filename,
            uploaded_at=r.uploaded_at,
            ats_score=r.analysis.ats_score if r.analysis else None,
        )
        for r in rows
    ]


@router.get("/{resume_id}/analysis", response_model=AnalysisOut)
def get_analysis(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = _get_owned_resume(db, resume_id, user)
    if not resume.analysis:
        raise HTTPException(404, "Analysis not found.")
    return _to_out(resume)


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = _get_owned_resume(db, resume_id, user)
    db.delete(resume)
    db.commit()