import tempfile
import unittest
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


class Phase6CodingTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.engine=create_engine(f"sqlite:///{(Path(self.tmp.name)/'coding.db').as_posix()}",connect_args={"check_same_thread":False})
        Base.metadata.create_all(self.engine); self.Session=sessionmaker(bind=self.engine,expire_on_commit=False)
        with self.Session() as db:
            first=User(firebase_uid="coding-one",email="coding-one@example.test",name="One",field="Technology",target_role="Software Developer")
            second=User(firebase_uid="coding-two",email="coding-two@example.test",name="Two",field="Technology",target_role="QA Tester")
            third=User(firebase_uid="coding-three",email="coding-three@example.test",name="Three",field="Technology",target_role="Finance Analyst")
            db.add_all([first,second,third]); db.commit(); self.uid=first.id; self.other=second.id; self.non_it=third.id
        def override_db():
            db=self.Session()
            try: yield db
            finally: db.close()
        def current(db:Session=Depends(get_db)): return db.query(User).filter_by(id=self.uid).first()
        async def fake_sandbox(language,source,tests):
            cases=[{"index":item["index"],"hidden":item["hidden"],"passed":True,"runtime_ms":2,"actual_output":item["expected_output"],"expected_output":item["expected_output"],"error_type":None} for item in tests]
            return {"status":"accepted","passed":len(cases),"total":len(cases),"runtime_ms":len(cases)*2,"memory_mb":4.0,"cases":cases}
        app.dependency_overrides[get_db]=override_db; app.dependency_overrides[get_current_user]=current
        app.state.coding_sandbox_executor=fake_sandbox
        self.client=TestClient(app)

    def tearDown(self):
        self.client.close(); app.dependency_overrides.clear()
        if hasattr(app.state,"coding_sandbox_executor"): del app.state.coding_sandbox_executor
        Base.metadata.drop_all(self.engine); self.engine.dispose(); self.tmp.cleanup()

    def test_problem_bank_hints_sample_hidden_submission_and_solution(self):
        response=self.client.get("/api/v1/coding/problems"); self.assertEqual(response.status_code,200,response.text)
        items=response.json(); self.assertGreaterEqual(len(items),8)
        self.assertTrue({"arrays","strings","hashing","trees","graphs","dynamic-programming","debugging","SQL","system-design"}.issubset({item["topic"] for item in items}))
        item=next(item for item in items if item["slug"]=="two-sum"); pid=item["id"]
        detail=self.client.get(f"/api/v1/coding/problems/{pid}"); self.assertEqual(detail.status_code,200,detail.text)
        self.assertTrue(detail.json()["public_tests"]); self.assertNotIn("hidden",detail.text)
        self.assertEqual(self.client.get(f"/api/v1/coding/problems/{pid}/solution").status_code,403)
        self.assertEqual(self.client.get(f"/api/v1/coding/problems/{pid}/hints/1").status_code,200)
        self.assertNotEqual(self.client.get(f"/api/v1/coding/problems/{pid}/hints/1").json()["hint"],self.client.get(f"/api/v1/coding/problems/{pid}/hints/2").json()["hint"])
        run=self.client.post(f"/api/v1/coding/problems/{pid}/run",json={"language":"python","source":"print('example')"})
        self.assertEqual(run.status_code,201,run.text); self.assertTrue(all(not result["hidden"] for result in run.json()["results"]))
        submitted=self.client.post(f"/api/v1/coding/problems/{pid}/submit",json={"language":"python","source":"print('example')"})
        self.assertEqual(submitted.status_code,201,submitted.text)
        hidden=[case for case in submitted.json()["results"] if case["hidden"]]
        self.assertTrue(hidden); self.assertIsNone(hidden[0]["expected_output"]); self.assertIsNone(hidden[0]["actual_output"])
        self.assertEqual(self.client.get(f"/api/v1/coding/problems/{pid}/solution").status_code,200)
        self.assertEqual(self.client.get(f"/api/v1/coding/submissions/{submitted.json()['id']}").status_code,200)
        self.uid=self.other
        self.assertEqual(self.client.get(f"/api/v1/coding/submissions/{submitted.json()['id']}").status_code,404)

    def test_sql_and_system_design_question_types(self):
        bank=self.client.get("/api/v1/coding/problems").json()
        sql=next(item for item in bank if item["kind"]=="sql")
        run=self.client.post(f"/api/v1/coding/problems/{sql['id']}/run",json={"language":"sql","source":"SELECT 1"})
        self.assertEqual(run.status_code,201,run.text)
        design=next(item for item in bank if item["kind"]=="written")
        answer=self.client.post(f"/api/v1/coding/problems/{design['id']}/answer",json={"answer":"Use a token bucket with shared atomic state, define fail behavior, concurrency and test boundaries."})
        self.assertEqual(answer.status_code,201,answer.text); self.assertEqual(answer.json()["status"],"reviewed")
        self.assertEqual(self.client.get(f"/api/v1/coding/problems/{design['id']}/solution").status_code,200)

    def test_coding_is_not_enabled_by_field_alone(self):
        self.uid=self.non_it
        self.assertEqual(self.client.get("/api/v1/coding/problems").status_code,403)
        self.assertEqual(self.client.post("/api/v1/coding/problems/1/run",json={"language":"python","source":"print(1)"}).status_code,403)

    def test_runner_unavailable_fails_closed(self):
        problems=self.client.get("/api/v1/coding/problems").json()
        problem=next(item for item in problems if item["slug"]=="two-sum")
        del app.state.coding_sandbox_executor
        try:
            with patch("app.services.coding_sandbox.settings.SANDBOX_SOCKET_PATH",str(Path(self.tmp.name)/"missing.sock")):
                response=self.client.post(f"/api/v1/coding/problems/{problem['id']}/run",json={"language":"python","source":"print('not executed')"})
            self.assertEqual(response.status_code,503,response.text)
        finally:
            async def fake_sandbox(language,source,tests):
                return {"status":"accepted","passed":len(tests),"total":len(tests),"runtime_ms":0,"memory_mb":None,"cases":[]}
            app.state.coding_sandbox_executor=fake_sandbox


if __name__=="__main__": unittest.main()
