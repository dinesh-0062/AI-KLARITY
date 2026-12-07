from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload
from app.models.interview import InterviewSession, InterviewTurn, InterviewReport

BANK = {
 "behavioral": ["Tell me about a time you handled a difficult problem at work.", "Describe a disagreement with a teammate and how you resolved it."],
 "hr": ["What motivates you in your work, and why this role?", "Describe a professional strength you rely on."],
 "technical": ["Explain a challenging technical problem relevant to {role} and how you would solve it.", "How do you validate the quality and reliability of your work in {role}?"],
 "case_study": ["How would you approach an unfamiliar problem in {role}? Walk through your assumptions."],
 "domain_specific": ["What domain risks or trade-offs matter most for a {role}?"],
 "system_design": ["Design a reliable system relevant to {role}. Explain the main components and trade-offs."],
 "mixed": ["Tell me about a time you solved a difficult problem relevant to {role}.", "How do you prioritize quality and speed in {role}?"],
}
DIMENSIONS = ("relevance", "structure", "depth", "communication", "role_fit")

def owned(db, uid, sid):
    row = db.query(InterviewSession).options(joinedload(InterviewSession.turns), joinedload(InterviewSession.reports)).filter_by(id=sid, user_id=uid).first()
    if not row: raise HTTPException(404, "Interview session not found.")
    return row

def make_turn(session, stage, question, qnum, scored=True, retry=None):
    number = max([t.turn_number for t in session.turns], default=0) + 1
    turn = InterviewTurn(turn_number=number, question_number=qnum, stage=stage, question=question, is_scored=scored, retry_of_turn_id=retry)
    session.turns.append(turn)
    return turn

def create_session(db, uid, req):
    typ=req.interview_type.lower().replace(" ", "_")
    if typ not in BANK: raise HTTPException(422, "Unsupported interview type.")
    if req.level not in {"Entry", "Intermediate", "Senior", "Entry level"}: raise HTTPException(422, "Unsupported experience level.")
    if req.difficulty not in {"easy", "medium", "hard"}: raise HTTPException(422, "Unsupported difficulty.")
    if req.persona not in {"friendly", "neutral", "strict"}: raise HTTPException(422, "Unsupported interviewer persona.")
    count=max(1, min(8, req.duration_minutes // 5))
    s=InterviewSession(user_id=uid, role=" ".join(req.role.split()), level=req.level, interview_type=typ, duration_minutes=req.duration_minutes, difficulty=req.difficulty, persona=req.persona, mode=req.mode, main_question_count=count)
    db.add(s); db.flush()
    make_turn(s,"warmup",f"Welcome. In a few sentences, please introduce yourself in the context of {s.role}.",0)
    db.commit(); db.refresh(s); return owned(db,uid,s.id)

def score_answer(turn, answer, role):
    words=answer.split(); low=answer.lower(); n=len(words)
    role_terms=[w.lower() for w in role.split() if len(w)>3]
    relevance=min(10, max(2, 4 + sum(t in low for t in role_terms)*2 + (2 if n>25 else 0)))
    structure=min(10, 4 + sum(x in low for x in ("first", "then", "finally", "situation", "task", "action", "result")))
    depth=min(10, 3 + (2 if n>35 else 0) + (2 if any(x in low for x in ("because", "for example", "for instance")) else 0) + (2 if any(x in low for x in ("result", "improved", "reduced", "increased")) else 0))
    communication=max(2,min(10, 4 + (2 if 35<=n<=180 else 0) + (1 if n>15 else 0) + (1 if answer.count(".")>=2 else 0) - (2 if n>260 else 0)))
    fit=min(10,max(3, 5 + sum(t in low for t in role_terms)))
    vals=[relevance,structure,depth,communication,fit]; overall=round(sum(vals)/len(vals))
    turn.answer=answer; turn.status="answered"; turn.answered_at=datetime.now(timezone.utc)
    turn.relevance_score=relevance; turn.structure_score=structure; turn.depth_score=depth; turn.communication_score=communication; turn.role_fit_score=fit; turn.overall_score=overall
    weak=[name for name,val in zip(DIMENSIONS,vals) if val<6]
    turn.score_explanation=f"Overall {overall}/10: relevance {relevance}, structure {structure}, depth {depth}, communication {communication}, role fit {fit}; this is deterministic mock feedback, not expert or AI evaluation."
    turn.feedback=("Strengthen " + ", ".join(weak) + " with a specific, truthful example and its outcome." if weak else "Clear evidence across the rubric; make sure each example is accurate and personally yours.")
    if overall<6: turn.better_answer="Use only verified details: ‘In [real context], I faced [challenge]. I took [actions I personally took], which led to [verified outcome]. I learned [lesson relevant to this role].’ Do not treat this template as a claim about your experience."

def build_report(db, s):
    scored=[t for t in s.turns if t.is_scored and t.overall_score is not None and t.retry_of_turn_id is None]
    avg=round(sum(t.overall_score for t in scored)/max(1,len(scored)))
    means={d:round(sum(getattr(t,d+"_score") or 0 for t in scored)/max(1,len(scored))) for d in DIMENSIONS}
    strengths=[f"{d.replace('_',' ').title()} averaged {v}/10 across scored answers." for d,v in means.items() if v>=7]
    weaknesses=[f"{d.replace('_',' ').title()} averaged {v}/10; practice a specific example focused on this skill." for d,v in means.items() if v<=5]
    if not strengths: strengths=["Keep practicing with accurate, role-relevant examples."]
    if not weaknesses: weaknesses=["No rubric dimension averaged below 6; continue adding specific evidence and outcomes."]
    plan=[f"Day {i+1}: Practice one {d.replace('_',' ')} answer using a truthful example; review the rubric feedback." for i,d in enumerate(sorted(means,key=means.get)[:3])]
    plan += ["Day 4: Practice a concise STAR response and check that each claim is accurate.","Day 5: Review role-specific fundamentals and explain one trade-off aloud.","Day 6: Repeat two questions; compare clarity and evidence.","Day 7: Run a short mock interview and choose the next skill to practice."]
    prev=db.query(InterviewReport).join(InterviewSession).filter(InterviewReport.user_id==s.user_id, InterviewSession.role.ilike(s.role), InterviewReport.session_id!=s.id).order_by(InterviewReport.created_at.desc()).first()
    comparison=f"Previous completed session: {prev.overall_rating}/10 ({avg-prev.overall_rating:+d} points)." if prev else "No earlier completed session for this role is available for comparison."
    report=InterviewReport(user_id=s.user_id,session_id=s.id,overall_rating=avg,overall_explanation=f"Average mock rubric score {avg}/10 across {len(scored)} scored answers. Deterministic heuristic feedback only; it does not assess factual accuracy or confidence.",strengths_text="\n".join(strengths),weaknesses_text="\n".join(weaknesses),improvement_plan_text="\n".join(plan),comparison_text=comparison)
    db.add(report); s.status="completed"; s.completed_at=datetime.now(timezone.utc); db.commit(); db.refresh(report); return report

def advance(db,s,turn,answer):
    if turn.status!="active": raise HTTPException(409,"This turn is not active.")
    if turn.stage not in {"candidate_questions","wrapup"} and not answer.strip(): raise HTTPException(422,"Answer cannot be empty.")
    turn.answer=answer.strip() or None; turn.status="answered"; turn.answered_at=datetime.now(timezone.utc)
    if turn.is_scored: score_answer(turn,answer,s.role)
    db.flush()
    if turn.retry_of_turn_id is not None:
        next_main_or_close(db,s,turn.question_number)
    elif turn.stage=="warmup":
        question=BANK[s.interview_type][0].format(role=s.role); make_turn(s,"main",question,1)
    elif turn.stage=="main":
        s.main_questions_asked+=1
        if turn.overall_score is not None and (turn.overall_score<=4 or turn.overall_score>=9) and s.follow_up_count<2:
            q="What specific steps or evidence support that answer?" if turn.overall_score<=4 else "What trade-off did you consider, and what would you improve next time?"
            s.follow_up_count+=1; make_turn(s,"followup",q,turn.question_number)
        else: next_main_or_close(db,s,turn.question_number)
    elif turn.stage=="followup": next_main_or_close(db,s,turn.question_number)
    elif turn.stage=="candidate_questions": make_turn(s,"wrapup","Thank you. Is there anything else you would like the interviewer to know?",s.main_questions_asked,False)
    elif turn.stage=="wrapup": return build_report(db,s)
    db.commit(); return None

def next_main_or_close(db,s,qnum):
    if s.main_questions_asked<s.main_question_count:
        idx=s.main_questions_asked % len(BANK[s.interview_type]); make_turn(s,"main",BANK[s.interview_type][idx].format(role=s.role),s.main_questions_asked+1)
    else: make_turn(s,"candidate_questions","What questions would you like to ask the interviewer? (You may answer ‘No questions’.)",s.main_questions_asked+1,False)

def report_out(report,s):
    from app.schemas.interview import ReportOut
    return ReportOut(id=report.id,session_id=s.id,role=s.role,overall_rating=report.overall_rating,overall_explanation=report.overall_explanation,strengths=report.strengths_text.splitlines(),weaknesses=report.weaknesses_text.splitlines(),improvement_plan=report.improvement_plan_text.splitlines(),comparison=report.comparison_text,turns=s.turns)


