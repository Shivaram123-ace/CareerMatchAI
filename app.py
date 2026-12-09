import io
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from flask import Flask, jsonify, request, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from werkzeug.security import check_password_hash, generate_password_hash

from matching import recommend_jobs

ROOT = Path(__file__).resolve().parent
db = SQLAlchemy()

SKILLS = [
    "python", "javascript", "typescript", "java", "sql", "postgresql", "mongodb",
    "react", "node.js", "flask", "django", "fastapi", "html", "css", "aws",
    "azure", "docker", "kubernetes", "git", "machine learning", "deep learning",
    "natural language processing", "nlp", "scikit-learn", "pandas", "numpy",
    "data analysis", "data visualization", "power bi", "tableau", "excel",
    "tensorflow", "pytorch", "rest api", "graphql", "agile", "communication",
    "project management", "leadership", "figma", "cybersecurity", "linux",
]

SEED_COMPANIES = [
    {"name": "Northstar Labs", "industry": "Technology", "location": "Remote"},
    {"name": "Verdant Analytics", "industry": "Data & Analytics", "location": "New York, NY"},
    {"name": "Orbit Financial", "industry": "FinTech", "location": "Remote"},
    {"name": "Cedar Health", "industry": "HealthTech", "location": "Austin, TX"},
    {"name": "Brightside Studio", "industry": "Product & Design", "location": "Remote"},
    {"name": "Atlas Cloud", "industry": "Cloud Infrastructure", "location": "Seattle, WA"},
]

SEED_JOBS = [
    {"title": "Junior Python Developer", "company": "Northstar Labs", "location": "Remote", "level": "Entry", "salary": "$72k–$92k", "experience_years": 1, "skills": ["python", "flask", "sql", "git", "rest api"], "description": "Build and maintain Python web services and REST APIs. Work with Flask, SQL databases, Git, code review, and a collaborative product team. Great role for an early-career developer."},
    {"title": "Data Analyst", "company": "Verdant Analytics", "location": "New York, NY", "level": "Entry", "salary": "$68k–$86k", "experience_years": 1, "skills": ["sql", "python", "pandas", "excel", "data visualization"], "description": "Turn complex datasets into clear insights. Use SQL, Python, pandas, Excel, and visualization tools to answer business questions and present findings to stakeholders."},
    {"title": "Machine Learning Engineer", "company": "Northstar Labs", "location": "Remote", "level": "Mid", "salary": "$118k–$154k", "experience_years": 3, "skills": ["python", "machine learning", "scikit-learn", "pandas", "docker", "aws"], "description": "Develop, evaluate, and deploy machine learning models using Python and scikit-learn. Build reliable data pipelines and services with Docker and cloud infrastructure."},
    {"title": "Frontend Developer", "company": "Brightside Studio", "location": "Remote", "level": "Entry", "salary": "$78k–$102k", "experience_years": 1, "skills": ["javascript", "react", "html", "css", "typescript", "figma"], "description": "Create accessible, polished interfaces with React, JavaScript, and TypeScript. Partner with product designers in Figma and deliver responsive web experiences."},
    {"title": "Backend Engineer", "company": "Orbit Financial", "location": "Remote", "level": "Mid", "salary": "$110k–$145k", "experience_years": 3, "skills": ["python", "postgresql", "docker", "aws", "rest api", "git"], "description": "Design secure financial APIs and backend services. Build with Python and PostgreSQL, deploy with Docker on AWS, and collaborate through code review and testing."},
    {"title": "Business Intelligence Analyst", "company": "Verdant Analytics", "location": "New York, NY", "level": "Mid", "salary": "$92k–$120k", "experience_years": 2, "skills": ["sql", "power bi", "tableau", "data analysis", "excel", "communication"], "description": "Own reporting and dashboard projects with SQL, Power BI, and Tableau. Translate stakeholder needs into measurable insights and communicate recommendations."},
    {"title": "NLP Research Associate", "company": "Cedar Health", "location": "Austin, TX", "level": "Mid", "salary": "$105k–$138k", "experience_years": 2, "skills": ["python", "natural language processing", "machine learning", "pytorch", "sql"], "description": "Apply NLP and machine learning to healthcare text. Prototype, evaluate, and document models using Python, PyTorch, and SQL while working with clinical teams."},
    {"title": "Cloud Platform Engineer", "company": "Atlas Cloud", "location": "Seattle, WA", "level": "Senior", "salary": "$135k–$175k", "experience_years": 5, "skills": ["aws", "docker", "kubernetes", "linux", "python", "git"], "description": "Operate production cloud platforms on AWS. Build infrastructure with Docker and Kubernetes, automate with Python, and improve Linux systems reliability."},
    {"title": "Product Designer", "company": "Brightside Studio", "location": "Remote", "level": "Entry", "salary": "$82k–$108k", "experience_years": 1, "skills": ["figma", "communication", "project management", "html", "css"], "description": "Design useful, inclusive product experiences. Use Figma for research-backed prototypes, collaborate with engineers, and communicate design decisions."},
    {"title": "Data Science Intern", "company": "Cedar Health", "location": "Austin, TX", "level": "Internship", "salary": "$28–$38/hr", "experience_years": 0, "skills": ["python", "pandas", "numpy", "machine learning", "sql"], "description": "Explore real-world health data with Python, pandas, NumPy, and SQL. Support exploratory analysis and machine-learning experiments with mentorship."},
]


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)


class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    skills = db.Column(db.JSON, nullable=False, default=list)
    experience_years = db.Column(db.Float, nullable=False, default=0)
    education = db.Column(db.Text, nullable=False, default="")
    certifications = db.Column(db.JSON, nullable=False, default=list)
    projects = db.Column(db.JSON, nullable=False, default=list)
    preferred_location = db.Column(db.String(120), nullable=False, default="")
    resume_filename = db.Column(db.String(255), nullable=False, default="")
    user = db.relationship("User", backref=db.backref("profile", uselist=False, cascade="all, delete-orphan"))


class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    industry = db.Column(db.String(120), nullable=False)
    location = db.Column(db.String(120), nullable=False)


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    level = db.Column(db.String(40), nullable=False)
    salary = db.Column(db.String(60), nullable=False)
    experience_years = db.Column(db.Float, nullable=False, default=0)
    skills = db.Column(db.JSON, nullable=False)
    description = db.Column(db.Text, nullable=False)
    company = db.relationship("Company", backref="jobs")


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Saved")
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    job = db.relationship("Job")
    __table_args__ = (db.UniqueConstraint("user_id", "job_id", name="unique_user_job_application"),)


def _profile_dict(profile):
    return {
        "skills": profile.skills or [],
        "experience_years": profile.experience_years,
        "education": profile.education,
        "certifications": profile.certifications or [],
        "projects": profile.projects or [],
        "preferred_location": profile.preferred_location,
        "resume_filename": profile.resume_filename,
    }


def _job_dict(job, recommendation=None):
    data = {
        "id": job.id,
        "title": job.title,
        "company": job.company.name,
        "industry": job.company.industry,
        "location": job.location,
        "level": job.level,
        "salary": job.salary,
        "experience_years": job.experience_years,
        "skills": job.skills,
        "description": job.description,
    }
    if recommendation:
        data.update(recommendation)
    return data


def _skills_from_text(text):
    lowered = text.lower()
    found = set()
    for skill in SKILLS:
        if re.search(r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])", lowered):
            found.add(skill)
    if "nlp" in found:
        found.add("natural language processing")
    return sorted(found)


def _parse_resume(upload):
    filename = upload.filename or ""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Please upload a PDF or DOCX resume.")
    content = upload.read()
    if not content:
        raise ValueError("The uploaded resume is empty.")
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        document = Document(io.BytesIO(content))
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        text += "\n" + "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ValueError("No readable text was found. Try a text-based PDF or DOCX file.")
    years = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|professional)", text, re.I)
    experience = float(years.group(1)) if years else 0
    education_match = re.search(r"[^.]{0,80}\b(?:bachelor|master|b\.?s\.?|m\.?s\.?|ph\.?d|degree|diploma)\b[^.]{0,100}", text, re.I)
    certifications = re.findall(r"[^.]{0,70}\b(?:certified|certification|certificate|AWS Certified|PMP|CompTIA)\b[^.]{0,90}", text, re.I)
    projects = re.findall(r"[^.]{0,70}\b(?:project|built|developed|implemented)\b[^.]{0,90}", text, re.I)
    return {
        "skills": _skills_from_text(text),
        "experience_years": experience,
        "education": education_match.group(0).strip() if education_match else "",
        "certifications": list(dict.fromkeys(item.strip() for item in certifications))[:8],
        "projects": list(dict.fromkeys(item.strip() for item in projects))[:8],
        "resume_filename": Path(filename).name[:255],
        "text": text[:12000],
    }


def create_app(test_config=None):
    app = Flask(__name__, static_folder="dist", static_url_path="/")
    database_url = os.environ.get("DATABASE_URL", "sqlite:///" + str(ROOT / "career_match.db"))
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key-change-me"),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
    )
    if test_config:
        app.config.update(test_config)
    if os.environ.get("FLASK_ENV") == "production" and not os.environ.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured in production.")
    db.init_app(app)

    @app.errorhandler(413)
    def file_too_large(_error):
        return jsonify(error="Resume must be 10 MB or smaller."), 413

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    @app.post("/api/auth/register")
    def register():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        if len(name) < 2 or len(name) > 100:
            return jsonify(error="Enter a name between 2 and 100 characters."), 400
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return jsonify(error="Enter a valid email address."), 400
        if len(password) < 8:
            return jsonify(error="Password must be at least 8 characters."), 400
        if User.query.filter_by(email=email).first():
            return jsonify(error="An account with that email already exists."), 409
        user = User(name=name, email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.flush()
        db.session.add(Profile(user_id=user.id))
        db.session.commit()
        session["user_id"] = user.id
        return jsonify(user={"name": user.name, "email": user.email}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, str(data.get("password", ""))):
            return jsonify(error="Email or password is incorrect."), 401
        session.clear()
        session["user_id"] = user.id
        return jsonify(user={"name": user.name, "email": user.email})

    @app.post("/api/auth/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    def current_user():
        user_id = session.get("user_id")
        return db.session.get(User, user_id) if user_id else None

    def require_user():
        user = current_user()
        if not user:
            return None, (jsonify(error="Please sign in to continue."), 401)
        return user, None

    @app.get("/api/auth/me")
    def me():
        user = current_user()
        if not user:
            return jsonify(user=None)
        return jsonify(user={"name": user.name, "email": user.email}, profile=_profile_dict(user.profile))

    @app.route("/api/profile", methods=["GET", "PUT"])
    def profile():
        user, error = require_user()
        if error:
            return error
        record = user.profile
        if request.method == "GET":
            return jsonify(profile=_profile_dict(record))
        data = request.get_json(silent=True) or {}
        skills = data.get("skills", record.skills)
        if not isinstance(skills, list) or not all(isinstance(item, str) for item in skills):
            return jsonify(error="Skills must be a list of words."), 400
        try:
            experience = max(0, min(60, float(data.get("experience_years", record.experience_years))))
        except (TypeError, ValueError):
            return jsonify(error="Experience must be a number."), 400
        record.skills = sorted(set(item.strip().lower() for item in skills if item.strip()))[:80]
        record.experience_years = experience
        record.preferred_location = str(data.get("preferred_location", record.preferred_location)).strip()[:120]
        db.session.commit()
        return jsonify(profile=_profile_dict(record))

    @app.post("/api/resume")
    def upload_resume():
        user, error = require_user()
        if error:
            return error
        upload = request.files.get("resume")
        if not upload:
            return jsonify(error="Choose a resume file to upload."), 400
        try:
            extracted = _parse_resume(upload)
        except (ValueError, OSError, PdfReadError, PackageNotFoundError) as exc:
            return jsonify(error=str(exc)), 400
        profile = user.profile
        profile.skills = extracted["skills"]
        profile.experience_years = extracted["experience_years"]
        profile.education = extracted["education"]
        profile.certifications = extracted["certifications"]
        profile.projects = extracted["projects"]
        profile.resume_filename = extracted["resume_filename"]
        db.session.commit()
        extracted.pop("text")
        return jsonify(profile=_profile_dict(profile), extracted=extracted)

    @app.get("/api/jobs")
    def jobs():
        user, error = require_user()
        if error:
            return error
        all_jobs = Job.query.order_by(Job.id).all()
        recommendations = recommend_jobs(user.profile, all_jobs)
        return jsonify(jobs=[_job_dict(job, recommendations[job.id]) for job in all_jobs])

    @app.get("/api/companies")
    def companies():
        user, error = require_user()
        if error:
            return error
        rows = Company.query.order_by(Company.name).all()
        recommendations = recommend_jobs(user.profile, Job.query.all())
        items = []
        for company in rows:
            roles = [job for job in company.jobs]
            top = max((recommendations[job.id]["match_score"] for job in roles), default=0)
            items.append({
                "name": company.name,
                "industry": company.industry,
                "location": company.location,
                "open_roles": len(roles),
                "match_score": top,
            })
        return jsonify(companies=sorted(items, key=lambda item: (-item["match_score"], item["name"])))

    @app.route("/api/applications", methods=["GET", "POST"])
    def applications():
        user, error = require_user()
        if error:
            return error
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            job = db.session.get(Job, data.get("job_id"))
            if not job:
                return jsonify(error="That job could not be found."), 404
            existing = Application.query.filter_by(user_id=user.id, job_id=job.id).first()
            if existing:
                return jsonify(error="This role is already in your tracker."), 409
            record = Application(user_id=user.id, job_id=job.id)
            db.session.add(record)
            db.session.commit()
            return jsonify(application={"id": record.id, "job_id": job.id, "status": record.status}), 201
        records = Application.query.filter_by(user_id=user.id).order_by(Application.created_at.desc()).all()
        return jsonify(applications=[{
            "id": item.id,
            "job_id": item.job_id,
            "title": item.job.title,
            "company": item.job.company.name,
            "location": item.job.location,
            "status": item.status,
            "created_at": item.created_at.isoformat(),
        } for item in records])

    @app.patch("/api/applications/<int:application_id>")
    def update_application(application_id):
        user, error = require_user()
        if error:
            return error
        record = Application.query.filter_by(id=application_id, user_id=user.id).first()
        if not record:
            return jsonify(error="Application not found."), 404
        status = (request.get_json(silent=True) or {}).get("status")
        if status not in {"Saved", "Applied", "Interview", "Offer", "Rejected"}:
            return jsonify(error="Choose a valid application status."), 400
        record.status = status
        db.session.commit()
        return jsonify(ok=True)

    @app.post("/api/chat")
    def chat():
        user, error = require_user()
        if error:
            return error
        question = str((request.get_json(silent=True) or {}).get("message", "")).strip()
        if not question or len(question) > 1000:
            return jsonify(error="Write a question of up to 1,000 characters."), 400
        profile = user.profile
        rows = Job.query.all()
        ranked = recommend_jobs(profile, rows, query=question)
        if re.search(r"\b(?:fit|best|match|suitable)\b", question.lower()):
            ordered_jobs = sorted(
                rows, key=lambda job: ranked[job.id]["match_score"], reverse=True
            )
        else:
            ordered_jobs = sorted(
                rows,
                key=lambda job: 0.65 * ranked[job.id]["relevance_score"]
                + 0.35 * ranked[job.id]["match_score"] / 100,
                reverse=True,
            )
        best = ordered_jobs[:3]
        context = []
        for job in best:
            match = ranked[job.id]
            context.append({
                "title": job.title,
                "company": job.company.name,
                "location": job.location,
                "salary": job.salary,
                "match_score": match["match_score"],
                "matched_skills": match["matched_skills"],
                "missing_skills": match["missing_skills"],
            })
        skills = ", ".join(profile.skills[:8]) if profile.skills else "no skills added yet"
        answer = (
            f"Based on your profile ({skills}), here are the most relevant roles in the current job catalog. "
            "These are catalog matches, not live vacancies; check each employer's careers page before applying."
        )
        if best:
            top = best[0]
            top_match = ranked[top.id]
            answer += (
                f"\n\n**{top.title} at {top.company.name}** — {top_match['match_score']}% profile match, "
                f"{top.location}, {top.salary}. "
            )
            if top_match["matched_skills"]:
                answer += "Your matching skills: " + ", ".join(top_match["matched_skills"]) + ". "
            if top_match["missing_skills"]:
                answer += "A useful next step is to build: " + ", ".join(top_match["missing_skills"][:3]) + "."
            if len(best) > 1:
                answer += "\n\nAlso worth exploring: " + "; ".join(
                    f"{job.title} at {job.company.name} ({ranked[job.id]['match_score']}% match)"
                    for job in best[1:]
                ) + "."
        else:
            answer += "\n\nAdd a few skills to your profile so I can find closer matches."
        return jsonify(answer=answer, sources=context)

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify(error="Not found."), 404
        target = ROOT / "dist" / path
        if path and target.is_file():
            return send_from_directory(app.static_folder, path)
        index_file = ROOT / "dist" / "index.html"
        if index_file.is_file():
            return send_from_directory(app.static_folder, "index.html")
        return jsonify(error="Frontend build not found. Run npm run build."), 503

    with app.app_context():
        db.create_all()
        if not Company.query.first():
            companies_by_name = {}
            for item in SEED_COMPANIES:
                record = Company(**item)
                db.session.add(record)
                companies_by_name[item["name"]] = record
            db.session.flush()
            for item in SEED_JOBS:
                job_data = dict(item)
                company_name = job_data.pop("company")
                db.session.add(Job(company_id=companies_by_name[company_name].id, **job_data))
            db.session.commit()
    return app


app = create_app()
