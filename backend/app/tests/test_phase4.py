import tempfile, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from app.core.security import get_current_user
from app.db.session import Base, get_db
from app.main import app
from app.models.user import User
from app.models.interview import VoiceMetrics
from app.services.audio_retention import purge_expired_audio

class Phase4InterviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.engine=create_engine(f"sqlite:///{(Path(self.tmp.name)/'test.db').as_posix()}",connect_args={"check_same_thread":False}); Base.metadata.create_all(self.engine); self.Session=sessionmaker(bind=self.engine,expire_on_commit=False)
        with self.Session() as db:
            a=User(firebase_uid="one",email="one@example.test",name="One"); b=User(firebase_uid="two",email="two@example.test",name="Two"); db.add_all([a,b]); db.commit(); self.uid=a.id; self.other=b.id
        def override_db():
            db=self.Session()
            try: yield db
            finally: db.close()
        def current(db:Session=Depends(get_db)): return db.query(User).filter_by(id=self.uid).first()
        app.dependency_overrides[get_db]=override_db; app.dependency_overrides[get_current_user]=current; self.client=TestClient(app)
    def tearDown(self):
        self.client.close(); app.dependency_overrides.clear(); Base.metadata.drop_all(self.engine); self.engine.dispose(); self.tmp.cleanup()
    def start(self,mode="text"):
        r=self.client.post('/api/v1/interviews',json={"role":"Product Manager","duration_minutes":5,"interview_type":"behavioral","mode":mode}); self.assertEqual(r.status_code,201,r.text); return r.json()
    def test_all_endpoints_and_flow(self):
        s=self.start(); sid=s['id']; self.assertEqual(s['turns'][0]['stage'],'warmup')
        self.assertEqual(self.client.get('/api/v1/interviews').status_code,200); self.assertEqual(self.client.get(f'/api/v1/interviews/{sid}').status_code,200)
        self.assertEqual(self.client.get(f'/api/v1/interviews/{sid}/report').status_code,409)
        self.assertEqual(self.client.post(f'/api/v1/interviews/{sid}/pause').status_code,200)
        s=self.client.post(f'/api/v1/interviews/{sid}/resume').json(); t=s['turns'][-1]
        r=self.client.post(f'/api/v1/interviews/{sid}/answers',json={"turn_id":t['id'],"answer":""}); self.assertEqual(r.status_code,422)
        r=self.client.post(f'/api/v1/interviews/{sid}/answers',json={"turn_id":t['id'],"answer":"I led a project, first I planned, then coordinated the team, finally we improved delivery by 20 percent."}); self.assertEqual(r.status_code,200,r.text); s=r.json()['session']; self.assertTrue(any(x['overall_score'] is not None for x in s['turns']))
        scored=next(x for x in s['turns'] if x['overall_score'] is not None)
        # retry is exercised with a fresh session while an active turn exists
        retry=self.client.post(f"/api/v1/interviews/{sid}/turns/{scored['id']}/retry"); self.assertEqual(retry.status_code,200,retry.text)
        # Drive through all remaining active turns; no answer contents are logged by the endpoint.
        s=retry.json()
        for _ in range(12):
            active=next((x for x in s['turns'] if x['status']=='active'),None)
            if not active: break
            out=self.client.post(f'/api/v1/interviews/{sid}/answers',json={"turn_id":active['id'],"answer":"I considered the situation, took a measurable action, and the result improved the team's process."})
            self.assertEqual(out.status_code,200,out.text); body=out.json()
            if body['report']:
                rep=body['report']; self.assertGreaterEqual(rep['overall_rating'],0); self.assertLessEqual(rep['overall_rating'],10); break
            s=body['session']
        final=self.client.get(f'/api/v1/interviews/{sid}/report'); self.assertEqual(final.status_code,200,final.text); self.assertTrue(final.json()['improvement_plan'])
    def test_owner_scope_and_invalid_setup(self):
        s=self.start(); self.uid=self.other
        self.assertEqual(self.client.get(f"/api/v1/interviews/{s['id']}").status_code,404)
        self.assertEqual(self.client.post(f"/api/v1/interviews/{s['id']}/pause").status_code,404)
        self.assertEqual(self.client.get(f"/api/v1/interviews/{s['id']}/report").status_code,404)
        self.assertEqual(self.client.post('/api/v1/interviews',json={"role":"x","interview_type":"unknown"}).status_code,422)

    def test_voice_metrics_are_separate_and_audio_requires_opt_in(self):
        s=self.start("voice"); sid=s["id"]; turn=s["turns"][0]
        answered=self.client.post(f"/api/v1/interviews/{sid}/answers",json={"turn_id":turn["id"],"answer":"I introduced my experience in a clear and relevant way."})
        self.assertEqual(answered.status_code,200,answered.text)
        turn_id=answered.json()["session"]["turns"][0]["id"]
        metrics={"words_per_minute":122,"filler_count":1,"pause_count":2,"average_pause_ms":840,"volume_consistency":79,"clarity_estimate":7,"confidence_estimate":6,"duration_seconds":18}
        rejected=self.client.post(f"/api/v1/interviews/{sid}/turns/{turn_id}/voice",data={"metrics":__import__("json").dumps(metrics),"retain_audio":"false","retention_days":"7"})
        self.assertEqual(rejected.status_code,422)
        saved=self.client.post(f"/api/v1/interviews/{sid}/turns/{turn_id}/voice",data={"metrics":__import__("json").dumps(metrics),"retain_audio":"true","retention_days":"7"},files={"audio":("sample.webm",b"\x1a\x45\xdf\xa3voice-sample","audio/webm")})
        self.assertEqual(saved.status_code,200,saved.text); self.assertTrue(saved.json()["audio_consent"]); self.assertEqual(saved.json()["audio_retention_days"],7)
        detail=self.client.get(f"/api/v1/interviews/{sid}").json(); self.assertEqual(detail["turns"][0]["voice_metrics"]["filler_count"],1)
        deleted=self.client.delete(f"/api/v1/interviews/{sid}/turns/{turn_id}/voice/audio"); self.assertEqual(deleted.status_code,204)
        after=self.client.get(f"/api/v1/interviews/{sid}").json()["turns"][0]["voice_metrics"]
        self.assertIsNotNone(after["audio_deleted_at"])
        self.assertEqual(self.client.delete(f"/api/v1/interviews/{sid}/turns/{turn_id}/voice/audio").status_code,404)

    def test_voice_metrics_are_owner_scoped_and_reject_text_sessions(self):
        text_session=self.start(); turn=text_session["turns"][0]
        text_answer=self.client.post(f"/api/v1/interviews/{text_session['id']}/answers",json={"turn_id":turn["id"],"answer":"A text interview answer with enough detail."}).json()
        turn_id=text_answer["session"]["turns"][0]["id"]
        metrics={"words_per_minute":100,"filler_count":0,"pause_count":0,"average_pause_ms":0,"clarity_estimate":8,"confidence_estimate":7,"duration_seconds":10}
        response=self.client.post(f"/api/v1/interviews/{text_session['id']}/turns/{turn_id}/voice",data={"metrics":__import__("json").dumps(metrics),"retain_audio":"false"})
        self.assertEqual(response.status_code,409)
        voice_session=self.start("voice"); self.uid=self.other
        self.assertEqual(self.client.get(f"/api/v1/interviews/{voice_session['id']}").status_code,404)
        self.assertEqual(self.client.delete(f"/api/v1/interviews/{voice_session['id']}/turns/{voice_session['turns'][0]['id']}/voice/audio").status_code,404)

    def test_retention_worker_erases_expired_audio(self):
        with self.Session() as db:
            from app.models.interview import InterviewSession, InterviewTurn
            session=InterviewSession(user_id=self.uid,role="Analyst",level="Entry",interview_type="hr",duration_minutes=5,difficulty="easy",persona="neutral",mode="voice",main_question_count=1)
            session.turns.append(InterviewTurn(turn_number=1,question_number=0,stage="warmup",question="Introduce yourself",answer="Sample",status="answered"))
            db.add(session); db.flush()
            metric=VoiceMetrics(user_id=self.uid,turn_id=session.turns[0].id,words_per_minute=100,filler_count=0,pause_count=0,average_pause_ms=0,clarity_estimate=7,confidence_estimate=7,duration_seconds=12,audio_consent=True,audio_retention_days=1,audio_data=b"private-audio",audio_mime_type="audio/webm",audio_expires_at=datetime.now(timezone.utc)-timedelta(seconds=1))
            db.add(metric); db.commit(); metric_id=metric.id
        with patch("app.services.audio_retention.SessionLocal", self.Session):
            self.assertEqual(purge_expired_audio(),1)
        with self.Session() as db:
            metric=db.query(VoiceMetrics).filter_by(id=metric_id).first()
            self.assertIsNone(metric.audio_data); self.assertIsNotNone(metric.audio_deleted_at)

if __name__=='__main__': unittest.main()
