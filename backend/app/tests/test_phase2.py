import io
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import get_current_user
from app.db.session import Base, get_db
from app.main import app
from app.models.market import MarketSnapshot
from app.models.resume import Resume
from app.models.user import User


def resume_docx() -> bytes:
    document = Document()
    document.add_paragraph("Taylor Candidate | taylor@example.test | +1 555 867 5309")
    document.add_paragraph("Professional Summary")
    document.add_paragraph("Operations professional with verified experience improving team reporting and service quality.")
    document.add_paragraph("Skills")
    document.add_paragraph("Excel, Project Management, Data Analysis, Communication")
    document.add_paragraph("Experience")
    document.add_paragraph("Coordinated weekly reports for a team of 12 and reduced manual work by 20%.")
    document.add_paragraph("Projects")
    document.add_paragraph("Built a scheduling process used by three departments.")
    document.add_paragraph("Education")
    document.add_paragraph("Bachelor of Business Administration, 2022")
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def resume_pdf() -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    }))
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
    })
    lines = [
        "Taylor Candidate | taylor@example.test", "Professional Summary",
        "Experienced operations professional supporting reporting and project delivery.",
        "Skills", "Excel, Project Management, Data Analysis, Communication", "Experience",
        "Coordinated weekly reports for a team of 12 and reduced manual work by 20%.",
        "Projects", "Built a scheduling process used by three departments.", "Education",
        "Bachelor of Business Administration, 2022",
    ]
    commands = ["BT /F1 10 Tf 40 750 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append("0 -18 Td")
        commands.append(f"({line}) Tj")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands + ["ET"]).encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


class Phase2EndpointsTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tempdir.name) / "test.db"
        self.engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.Session() as db:
            first = User(firebase_uid="phase2-user-1", email="one@example.test", name="One")
            second = User(firebase_uid="phase2-user-2", email="two@example.test", name="Two")
            db.add_all([first, second])
            db.commit()
            self.user_id = first.id
            self.other_user_id = second.id

        def override_db():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=self.user_id)
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        self.tempdir.cleanup()

    def upload(self, file_bytes=None, filename="resume.docx", target_role="Operations Manager"):
        return self.client.post(
            "/api/v1/resumes",
            data={"target_role": target_role},
            files={"file": (filename, file_bytes if file_bytes is not None else resume_docx())},
        )

    def test_upload_parses_scores_and_stores_version(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result["target_role"], "Operations Manager")
        self.assertIn("experience", result["parsed_resume"])
        self.assertTrue(result["parsed_resume"]["projects"])
        self.assertTrue(result["parsed_resume"]["education"])
        self.assertIn("Excel", result["parsed_resume"]["skills"])
        self.assertTrue(0 <= result["overall_score"] <= 100)
        self.assertEqual(len(result["top_fixes"]), 5)
        self.assertTrue(result["missing_skills"])
        self.assertTrue(result["section_feedback"])

    def test_pdf_upload_is_parsed_from_content(self):
        response = self.upload(file_bytes=resume_pdf(), filename="candidate.pdf")
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["parsed_resume"]["contact"]["name"], "Taylor Candidate")

    def test_content_sniffing_rejects_extension_spoof(self):
        response = self.upload(file_bytes=b"not a pdf or docx", filename="resume.pdf")
        self.assertEqual(response.status_code, 400)

    def test_upload_enforces_five_megabyte_limit(self):
        response = self.upload(file_bytes=b"%PDF" + b"x" * (5 * 1024 * 1024), filename="resume.pdf")
        self.assertEqual(response.status_code, 413)

    def test_list_analysis_and_delete_endpoints(self):
        created = self.upload().json()
        resume_id = created["resume_id"]
        listed = self.client.get("/api/v1/resumes")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()[0]["id"], resume_id)
        analysis = self.client.get(f"/api/v1/resumes/{resume_id}/analysis")
        self.assertEqual(analysis.status_code, 200)
        deleted = self.client.delete(f"/api/v1/resumes/{resume_id}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(f"/api/v1/resumes/{resume_id}/analysis").status_code, 404)

    def test_resume_owner_is_required_for_analysis_and_delete(self):
        resume = self.upload().json()
        with self.Session() as db:
            row = db.query(Resume).filter(Resume.id == resume["resume_id"]).first()
            row.user_id = self.other_user_id
            db.commit()
        self.assertEqual(self.client.get(f"/api/v1/resumes/{resume['resume_id']}/analysis").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/resumes/{resume['resume_id']}").status_code, 404)

    def test_market_endpoint_returns_labeled_sample_and_caches_for_24h(self):
        url = "/api/v1/market?role=Marketing%20Manager&region=Global"
        first = self.client.get(url)
        self.assertEqual(first.status_code, 200, first.text)
        payload = first.json()
        self.assertTrue(payload["estimated"])
        self.assertIn("estimated", payload["source"].lower())
        self.assertTrue(payload["last_updated"])
        self.assertGreater(payload["open_positions"], 0)
        self.assertEqual(payload["top_companies"], [])
        second = self.client.get(url)
        self.assertEqual(second.status_code, 200)
        with self.Session() as db:
            self.assertEqual(db.query(MarketSnapshot).count(), 1)
        self.assertEqual(first.json()["last_updated"].removesuffix("Z"), second.json()["last_updated"].removesuffix("Z"))

    def test_reupload_same_role_keeps_versions_and_reports_score_change(self):
        first = self.upload().json()
        second = self.upload().json()
        self.assertNotEqual(first["resume_id"], second["resume_id"])
        self.assertEqual(second["score_improvement"], second["overall_score"] - first["overall_score"])
        self.assertEqual(len(self.client.get("/api/v1/resumes").json()), 2)

    def test_market_role_is_required(self):
        self.assertEqual(self.client.get("/api/v1/market").status_code, 422)

    def test_alembic_phase2_migration_preserves_existing_rows(self):
        backend_dir = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            db_file = Path(directory) / "upgrade.db"
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
            base_cmd = [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade"]
            baseline = subprocess.run(base_cmd + ["d6f06e9e0c55"], cwd=backend_dir, env=env, capture_output=True, text=True)
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            with closing(sqlite3.connect(db_file)) as connection, connection:
                connection.execute("INSERT INTO users (firebase_uid, email, name, created_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)", ("preserve-user", "preserve@example.test", "Preserve"))
                connection.execute("INSERT INTO resumes (user_id, filename, extracted_text, uploaded_at) VALUES (1, ?, ?, CURRENT_TIMESTAMP)", ("keep.docx", "old resume text"))
                connection.execute("INSERT INTO resume_analyses (resume_id, ats_score, skills, strengths, weaknesses, suggestions, created_at) VALUES (1, 61, '[]', '[]', '[]', '[]', CURRENT_TIMESTAMP)")
            upgrade = subprocess.run(base_cmd + ["head"], cwd=backend_dir, env=env, capture_output=True, text=True)
            self.assertEqual(upgrade.returncode, 0, upgrade.stderr)
            with closing(sqlite3.connect(db_file)) as connection, connection:
                self.assertEqual(connection.execute("SELECT count(*) FROM users").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT filename FROM resumes").fetchone()[0], "keep.docx")
                self.assertEqual(connection.execute("SELECT ats_score FROM resume_analyses").fetchone()[0], 61)


if __name__ == "__main__":
    unittest.main()
