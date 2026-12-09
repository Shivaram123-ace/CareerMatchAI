import io

import pytest
from docx import Document

from app import create_app, db


@pytest.fixture()
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-key",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "WTF_CSRF_ENABLED": False,
    })
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def register(client, email="person@example.com"):
    return client.post("/api/auth/register", json={
        "name": "Taylor Candidate",
        "email": email,
        "password": "secure-pass-123",
    })


def test_health_and_frontend_fallback(client):
    assert client.get("/api/health").json == {"status": "ok"}
    response = client.get("/")
    assert response.status_code == 200
    assert b'<div id="root"></div>' in response.data


def test_registration_login_and_private_routes(client):
    assert client.get("/api/jobs").status_code == 401
    response = register(client)
    assert response.status_code == 201
    assert response.json["user"]["name"] == "Taylor Candidate"
    assert register(client).status_code == 409
    client.post("/api/auth/logout")
    response = client.post("/api/auth/login", json={
        "email": "person@example.com",
        "password": "secure-pass-123",
    })
    assert response.status_code == 200
    assert client.get("/api/jobs").status_code == 200


def test_profile_matching_resume_and_application_tracker(client):
    register(client)
    saved = client.put("/api/profile", json={
        "skills": ["python", "flask", "sql"],
        "experience_years": 2,
        "preferred_location": "Remote",
    })
    assert saved.status_code == 200
    matches = client.get("/api/jobs").json["jobs"]
    python_role = next(job for job in matches if job["title"] == "Junior Python Developer")
    assert python_role["match_score"] > 0
    assert "python" in python_role["matched_skills"]
    assert python_role["missing_skills"]
    assert python_role["location_match"] is True
    assert python_role["experience_gap_years"] == 0
    remote_score = python_role["match_score"]
    client.put("/api/profile", json={
        "skills": ["python", "flask", "sql"],
        "experience_years": 2,
        "preferred_location": "New York",
    })
    located_role = next(
        job for job in client.get("/api/jobs").json["jobs"]
        if job["title"] == "Junior Python Developer"
    )
    assert located_role["location_match"] is False
    assert located_role["match_score"] == remote_score - 10
    created = client.post("/api/applications", json={"job_id": python_role["id"]})
    assert created.status_code == 201
    assert client.post("/api/applications", json={"job_id": python_role["id"]}).status_code == 409
    application_id = created.json["application"]["id"]
    assert client.patch(f"/api/applications/{application_id}", json={"status": "Interview"}).status_code == 200
    assert client.get("/api/applications").json["applications"][0]["status"] == "Interview"
    upload = client.post("/api/resume", data={
        "resume": (io.BytesIO(b"Python SQL Flask"), "resume.txt"),
    }, content_type="multipart/form-data")
    assert upload.status_code == 400
    assert "PDF or DOCX" in upload.json["error"]


def test_chat_is_grounded_in_job_catalog(client):
    register(client)
    client.put("/api/profile", json={"skills": ["react", "javascript"], "experience_years": 1})
    response = client.post("/api/chat", json={"message": "Which role fits me best?"})
    assert response.status_code == 200
    assert response.json["sources"][0]["match_score"] == max(
        source["match_score"] for source in response.json["sources"]
    )
    assert "Frontend Developer" in response.json["answer"]
    assert response.json["sources"]


def test_resume_upload_rejects_missing_file(client):
    register(client)
    response = client.post("/api/resume", data={}, content_type="multipart/form-data")
    assert response.status_code == 400
    assert "Choose a resume" in response.json["error"]


def test_docx_resume_is_parsed_in_memory(client):
    register(client)
    document = Document()
    document.add_paragraph("Python, SQL, Flask. 3 years of professional experience.")
    document.add_paragraph("Bachelor of Science degree. AWS Certified.")
    document.add_paragraph("Built a portfolio project.")
    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)
    response = client.post("/api/resume", data={
        "resume": (buffer, "candidate.docx"),
    }, content_type="multipart/form-data")
    assert response.status_code == 200
    assert {"python", "sql", "flask"}.issubset(response.json["profile"]["skills"])
    assert response.json["profile"]["experience_years"] == 3
    assert response.json["profile"]["education"]
    assert response.json["profile"]["certifications"]
    assert response.json["profile"]["projects"]
