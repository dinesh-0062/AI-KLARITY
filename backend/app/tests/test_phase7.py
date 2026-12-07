import tempfile
import unittest
from pathlib import Path
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import get_current_user
from app.db.session import Base, get_db
from app.main import app
from app.models.resume import Resume, ResumeAnalysis
from app.models.user import User


class AnalyticsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{(Path(self.tmp.name) / 'analytics.db').as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.Session() as db:
            self.user = User(firebase_uid="analytics-one", email="analytics-one@example.test", name="One")
            self.other = User(firebase_uid="analytics-two", email="analytics-two@example.test", name="Two")
            db.add_all([self.user, self.other]); db.commit()
            self.user_id, self.other_id = self.user.id, self.other.id
            db.add(Resume(user_id=self.user_id, filename="private.pdf", extracted_text="private text", target_role="Engineer"))
            foreign_resume = Resume(user_id=self.other_id, filename="other.pdf", extracted_text="private foreign text", target_role="Analyst")
            db.add(foreign_resume); db.flush()
            db.add(ResumeAnalysis(resume_id=foreign_resume.id, overall_score=99, ats_score=99, skills=["secret"], strengths=[], weaknesses=[], suggestions=[]))
            db.commit()

        def override_db():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()

        def current(_db: Session = Depends(get_db)):
            with self.Session() as db:
                return db.get(User, self.user_id)

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = current
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close(); app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine); self.engine.dispose(); self.tmp.cleanup()

    def test_empty_summary_is_truthful_and_owner_scoped(self):
        response = self.client.get("/api/v1/analytics")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertFalse(data["has_activity"])
        self.assertIsNone(data["readiness_score"])
        self.assertEqual(data["resume"]["count"], 0)
        self.assertEqual(data["interview"]["sessions"], 0)
        self.assertEqual(data["next_action"], "Upload a resume")
        self.assertNotIn("private foreign text", response.text)
        self.assertNotIn("secret", response.text)


if __name__ == "__main__":
    unittest.main()
