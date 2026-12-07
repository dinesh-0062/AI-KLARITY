from fastapi import APIRouter, Depends, HTTPException, Path, Request
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.coding import CodingSubmission
from app.models.user import User
from app.schemas.coding import CodingAnswerRequest, CodingHintOut, CodingProblemDetail, CodingProblemOut, CodingRunRequest, CodingSolutionOut, CodingSubmissionOut
from app.services.coding_bank import ensure_seeded, list_problems
from app.services.coding_sandbox import run_in_sandbox
from app.services.coding_service import get_submission, owned_problem, problem_out, require_it, save_submission, submission_out

router=APIRouter(prefix="/coding",tags=["coding"])

def _executor(request:Request):
    return getattr(request.app.state,"coding_sandbox_executor",run_in_sandbox)

@router.get("/problems",response_model=list[CodingProblemOut])
def problems(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user)
    return [problem_out(problem,False) for problem in list_problems(db)]

@router.get("/problems/{problem_id}",response_model=CodingProblemDetail)
def problem_detail(problem_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user); ensure_seeded(db)
    return problem_out(owned_problem(db,problem_id))

@router.get("/problems/{problem_id}/hints/{level}",response_model=CodingHintOut)
def hint(problem_id:int,level:int=Path(ge=1,le=3),db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user); ensure_seeded(db); problem=owned_problem(db,problem_id)
    return {"level":level,"hint":problem.hints_text.splitlines()[level-1]}

@router.post("/problems/{problem_id}/run",response_model=CodingSubmissionOut,status_code=201)
async def run_samples(problem_id:int,request:CodingRunRequest,req:Request,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return await _run(problem_id,request,req,db,user,hidden=False)

@router.post("/problems/{problem_id}/submit",response_model=CodingSubmissionOut,status_code=201)
async def submit(problem_id:int,request:CodingRunRequest,req:Request,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return await _run(problem_id,request,req,db,user,hidden=True)

async def _run(problem_id,request,req,db,user,hidden):
    require_it(user); ensure_seeded(db); problem=owned_problem(db,problem_id)
    if problem.kind=="written" or request.language not in [item.language for item in problem.languages]:
        raise HTTPException(422,"Choose a language supported by this problem.")
    cases=[case for case in problem.tests if hidden or not case.hidden]
    if not cases: raise HTTPException(422,"This problem has no executable test cases.")
    payload=[{"index":index,"input":case.input_data,"expected_output":case.expected_output,"hidden":case.hidden} for index,case in enumerate(cases,start=1)]
    result=await _executor(req)(request.language,request.source,payload)
    row=save_submission(db,user.id,problem,request.language,request.source,"submit" if hidden else "sample",result)
    return submission_out(row)

@router.post("/problems/{problem_id}/answer",response_model=CodingSubmissionOut,status_code=201)
def written_answer(problem_id:int,request:CodingAnswerRequest,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user); ensure_seeded(db); problem=owned_problem(db,problem_id)
    if problem.kind!="written": raise HTTPException(422,"This problem expects executable code.")
    concepts=[word.strip().casefold() for word in problem.review_keywords.split(",") if word.strip()]
    matched=sum(1 for concept in concepts if concept in request.answer.casefold())
    result={"status":"reviewed","passed":matched,"total":len(concepts),"runtime_ms":None,"memory_mb":None,"cases":[]}
    row=save_submission(db,user.id,problem,"system_design",request.answer,"answer",result)
    row.review_correctness=f"Practice rubric: {matched}/{len(concepts)} key concepts appear in the response. This heuristic does not assess design quality or correctness."
    row.review_complexity="Not applicable to this short design response."
    row.review_style="Keep the answer concise, structured, and specific to the stated constraints."
    row.review_edge_cases="Consider failure behavior, bursts, concurrency, and testing where relevant."
    row.review_approach=problem.solution_text
    db.commit(); db.refresh(row)
    return submission_out(row)

@router.get("/problems/{problem_id}/solution",response_model=CodingSolutionOut)
def solution(problem_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user); ensure_seeded(db); problem=owned_problem(db,problem_id)
    submitted=db.query(CodingSubmission).filter_by(user_id=user.id,problem_id=problem.id).filter(CodingSubmission.submission_type.in_(["submit","answer"])).first()
    if not submitted: raise HTTPException(403,"Submit an attempt before viewing the solution.")
    return {"problem_id":problem.id,"solution":problem.solution_text,"complexity_time":problem.complexity_time,"complexity_space":problem.complexity_space}

@router.get("/submissions/{submission_id}",response_model=CodingSubmissionOut)
def submission_detail(submission_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    require_it(user)
    return submission_out(get_submission(db,user.id,submission_id))
