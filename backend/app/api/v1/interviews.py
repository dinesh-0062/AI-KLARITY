from datetime import datetime, timedelta, timezone
import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.interview import InterviewSession, InterviewTurn, InterviewReport, VoiceMetrics
from app.schemas.interview import InterviewCreate, AnswerCreate, SessionOut, VoiceMetricsCreate, VoiceMetricsOut
from app.services.interview_service import owned, create_session, advance, make_turn, build_report, report_out

router=APIRouter(prefix="/interviews",tags=["interviews"])

@router.post("",response_model=SessionOut,status_code=201)
def start(req:InterviewCreate,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return create_session(db,user.id,req)

@router.get("",response_model=list[SessionOut])
def listing(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return db.query(InterviewSession).options(joinedload(InterviewSession.turns)).filter_by(user_id=user.id).order_by(InterviewSession.created_at.desc()).limit(50).all()

@router.get("/{session_id}",response_model=SessionOut)
def detail(session_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return owned(db,user.id,session_id)

@router.post("/{session_id}/answers")
def answer(session_id:int,req:AnswerCreate,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    if s.status!="active": raise HTTPException(409,"Interview is not active.")
    turn=next((t for t in s.turns if t.id==req.turn_id),None)
    active=next((t for t in reversed(s.turns) if t.status=="active"),None)
    if not turn or not active or active.id!=turn.id: raise HTTPException(409,"Turn is not the active question.")
    report=advance(db,s,turn,req.answer)
    if report: return {"session":SessionOut.model_validate(s, from_attributes=True).model_dump(),"report":report_out(report,s).model_dump()}
    return {"session":SessionOut.model_validate(s, from_attributes=True).model_dump(),"report":None}

@router.post("/{session_id}/pause",response_model=SessionOut)
def pause(session_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    if s.status!="active": raise HTTPException(409,"Only active interviews can be paused.")
    s.status="paused"; db.commit(); return owned(db,user.id,session_id)

@router.post("/{session_id}/resume",response_model=SessionOut)
def resume(session_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    if s.status!="paused": raise HTTPException(409,"Only paused interviews can be resumed.")
    s.status="active"; db.commit(); return owned(db,user.id,session_id)

@router.post("/{session_id}/turns/{turn_id}/retry",response_model=SessionOut)
def retry(session_id:int,turn_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    if s.status!="active": raise HTTPException(409,"Interview is not active.")
    source=next((t for t in s.turns if t.id==turn_id),None)
    if not source or not source.is_scored or source.status!="answered": raise HTTPException(404,"Scored answer not found.")
    active=next((t for t in s.turns if t.status=="active"),None)
    if active: active.status="skipped"
    make_turn(s,source.stage,source.question,source.question_number,True,source.id)
    db.commit(); return owned(db,user.id,session_id)

@router.get("/{session_id}/report")
def report(session_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    if s.status!="completed": raise HTTPException(409,"Interview report is not ready.")
    row=db.query(InterviewReport).filter_by(session_id=s.id,user_id=user.id).order_by(InterviewReport.created_at.desc()).first()
    if not row: raise HTTPException(404,"Interview report not found.")
    return report_out(row,s)

@router.post("/{session_id}/turns/{turn_id}/voice", response_model=VoiceMetricsOut)
async def save_voice_metrics(
    session_id: int,
    turn_id: int,
    metrics: str = Form(...),
    retain_audio: bool = Form(False),
    retention_days: int | None = Form(None),
    audio: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    s = owned(db, user.id, session_id)
    if s.mode != "voice":
        raise HTTPException(409, "Voice metrics can only be saved for a voice session.")
    turn = next((item for item in s.turns if item.id == turn_id), None)
    if not turn or turn.status != "answered":
        raise HTTPException(404, "Answered turn not found.")
    try:
        values = VoiceMetricsCreate.model_validate(json.loads(metrics))
    except Exception as exc:
        raise HTTPException(422, "Voice metrics are invalid.") from exc
    if retain_audio and retention_days not in {1, 7, 30}:
        raise HTTPException(422, "Choose a 1, 7, or 30 day audio retention period.")
    if not retain_audio and (audio is not None or retention_days is not None):
        raise HTTPException(422, "Audio retention details require explicit consent.")
    raw = None
    mime = None
    if audio is not None:
        raw = await audio.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise HTTPException(413, "Audio clips must be 8 MB or smaller.")
        mime = (audio.content_type or "").lower().split(";")[0]
        signatures = {"audio/webm": raw.startswith(bytes.fromhex("1a45dfa3")), "audio/wav": raw.startswith(b"RIFF") and raw[8:12] == b"WAVE", "audio/mp4": b"ftyp" in raw[:16], "audio/mpeg": raw.startswith(b"ID3")}
        if not retain_audio:
            raise HTTPException(422, "Audio is transient unless retention is explicitly enabled.")
        if mime not in signatures or not signatures[mime]:
            raise HTTPException(415, "Audio content does not match a supported recording format.")
    current = db.query(VoiceMetrics).filter_by(turn_id=turn.id, user_id=user.id).first()
    if current:
        raise HTTPException(409, "Voice metrics have already been saved for this answer.")
    row = VoiceMetrics(
        user_id=user.id, turn_id=turn.id, **values.model_dump(), audio_consent=retain_audio,
        audio_retention_days=retention_days if retain_audio else None,
        audio_data=raw if retain_audio else None, audio_mime_type=mime if raw else None,
        audio_expires_at=datetime.now(timezone.utc) + timedelta(days=retention_days) if raw and retention_days else None,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row

@router.delete("/{session_id}/turns/{turn_id}/voice/audio", status_code=204)
def delete_retained_audio(session_id:int,turn_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    s=owned(db,user.id,session_id)
    row=db.query(VoiceMetrics).join(InterviewTurn).filter(InterviewTurn.id==turn_id,InterviewTurn.session_id==s.id,VoiceMetrics.user_id==user.id).first()
    if not row: raise HTTPException(404,"Voice metrics not found.")
    if row.audio_data is None: raise HTTPException(404,"No retained audio is available.")
    row.audio_data=None; row.audio_mime_type=None; row.audio_deleted_at=datetime.now(timezone.utc); db.commit()


