import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import get_current_user
from app.db.session import Base, get_db
from app.main import app
from app.models.roadmap import Roadmap, RoadmapDay
from app.models.user import User


class Phase3EndpointsTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tempdir.name) / "phase3.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.Session() as db:
            first = User(firebase_uid="phase3-user-1", email="p3-one@example.test", name="One")
            second = User(firebase_uid="phase3-user-2", email="p3-two@example.test", name="Two")
            db.add_all([first, second])
            db.commit()
            self.user_id = first.id
            self.other_user_id = second.id
        self.active_user_id = self.user_id

        def override_db():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()

        def override_user(db: Session = Depends(get_db)):
            return db.query(User).filter(User.id == self.active_user_id).first()

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = override_user
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        self.tempdir.cleanup()

    def create_plan(self, days=7):
        response = self.client.post("/api/v1/roadmaps", json={
            "target_role": "Operations Manager", "field": "Operations",
            "experience_level": "Entry level", "duration_days": days,
            "daily_study_minutes": 60,
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_today_empty_state(self):
        response = self.client.get("/api/v1/roadmaps/today")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["roadmap_id"])
        self.assertIn("onboarding", response.json()["next_action"].lower())

    def test_create_list_and_detail_roadmap(self):
        created = self.create_plan()
        self.assertEqual(len(created["days"]), 7)
        self.assertEqual(created["days"][0]["scheduled_for"], date.today().isoformat())
        self.assertTrue(created["days"][5]["goal"].lower().find("review") >= 0)
        self.assertIn("mock interview", created["days"][6]["goal"].lower())
        self.assertTrue(created["days"][0]["mini_quiz"])
        self.assertFalse(any("https://" in item for item in created["days"][0]["resources"]))
        listed = self.client.get("/api/v1/roadmaps")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()[0]["id"], created["id"])
        detail = self.client.get(f"/api/v1/roadmaps/{created['id']}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["target_role"], "Operations Manager")

    def test_today_checklist_and_auto_rebalance(self):
        plan = self.create_plan()
        with self.Session() as db:
            first = db.query(RoadmapDay).filter_by(roadmap_id=plan["id"], day_number=1).first()
            first.scheduled_for = date.today() - timedelta(days=2)
            db.commit()
        today = self.client.get("/api/v1/roadmaps/today")
        self.assertEqual(today.status_code, 200, today.text)
        self.assertEqual(today.json()["day"]["day_number"], 2)
        roadmap = self.client.get(f"/api/v1/roadmaps/{plan['id']}").json()
        shifted_first = next(day for day in roadmap["days"] if day["day_number"] == 1)
        self.assertGreater(shifted_first["scheduled_for"], date.today().isoformat())
        updated = self.client.patch(f"/api/v1/roadmaps/{plan['id']}/days/2", json={"completed": True})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["completed_days"], 1)
        self.assertEqual(self.client.get("/api/v1/roadmaps/today").json()["day"]["day_number"], 3)

    def test_explicit_rebalance_endpoint(self):
        plan = self.create_plan()
        with self.Session() as db:
            first = db.query(RoadmapDay).filter_by(roadmap_id=plan["id"], day_number=1).first()
            first.scheduled_for = date.today() - timedelta(days=1)
            db.commit()
        response = self.client.post(f"/api/v1/roadmaps/{plan['id']}/rebalance")
        self.assertEqual(response.status_code, 200, response.text)
        first = next(day for day in response.json()["days"] if day["day_number"] == 1)
        self.assertGreater(first["scheduled_for"], date.today().isoformat())

    def test_roadmap_and_day_authorization_is_owner_scoped(self):
        plan = self.create_plan()
        self.active_user_id = self.other_user_id
        self.assertEqual(self.client.get(f"/api/v1/roadmaps/{plan['id']}").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/roadmaps/{plan['id']}/days/1", json={"completed": True}).status_code, 404)

    def test_profile_onboarding_update(self):
        response = self.client.put("/api/v1/profile", json={
            "field": "Finance", "target_role": "Finance Analyst", "experience_level": "Intermediate",
            "preferred_language": "English", "daily_study_minutes": 90, "onboarding_completed": True,
        })
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["onboarding_completed"])
        self.assertEqual(response.json()["daily_study_minutes"], 90)
        with self.Session() as db:
            saved = db.query(User).filter_by(id=self.user_id).first()
            self.assertEqual(saved.target_role, "Finance Analyst")


if __name__ == "__main__":
    unittest.main()
