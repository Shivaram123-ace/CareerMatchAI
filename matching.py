from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


LEARNING_PATHS = {
    "python": "Build a small Python project and practice functions, data structures, and testing.",
    "sql": "Practice joins, aggregations, and window functions with a public sample database.",
    "react": "Create a small accessible React app and deploy it to a free static hosting service.",
    "docker": "Containerize a small web app and learn image builds, ports, and environment variables.",
    "aws": "Start with AWS Cloud Practitioner learning materials and deploy a small serverless app.",
    "machine learning": "Work through a scikit-learn classification project, including evaluation and error analysis.",
    "scikit-learn": "Build and evaluate an end-to-end scikit-learn pipeline on a public dataset.",
    "pandas": "Practice cleaning, grouping, and joining a real CSV dataset with pandas.",
    "data visualization": "Create a clear, annotated dashboard from a public dataset.",
    "typescript": "Convert a small JavaScript app to TypeScript and define its API data types.",
    "kubernetes": "Learn core Kubernetes concepts with a local kind cluster and a sample container.",
}


def recommend_jobs(profile, jobs, query=""):
    profile_skills = {skill.lower() for skill in (profile.skills or [])}
    profile_text = " ".join(
        [*profile_skills, profile.education or "", *[str(item) for item in (profile.projects or [])]]
    )
    descriptions = [profile_text or "candidate profile"] + [
        " ".join([job.title, job.description, " ".join(job.skills or [])]) for job in jobs
    ]
    if query:
        descriptions.append(query)
    try:
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(descriptions)
        profile_similarities = cosine_similarity(matrix[0:1], matrix[1:1 + len(jobs)]).ravel()
        query_similarities = (
            cosine_similarity(matrix[-1:], matrix[1:1 + len(jobs)]).ravel()
            if query else profile_similarities
        )
    except ValueError:
        profile_similarities = [0.0] * len(jobs)
        query_similarities = [0.0] * len(jobs)
    results = {}
    for index, job in enumerate(jobs):
        required = {skill.lower() for skill in (job.skills or [])}
        matched = sorted(profile_skills & required)
        missing = sorted(required - profile_skills)
        skill_score = len(matched) / len(required) if required else 0
        experience_score = min(profile.experience_years / job.experience_years, 1) if job.experience_years else 1
        semantic_score = float(profile_similarities[index])
        preferred_location = (profile.preferred_location or "").strip().lower()
        job_location = job.location.strip().lower()
        location_score = (
            1.0 if not preferred_location or preferred_location == "anywhere"
            else 1.0 if preferred_location in job_location or job_location in preferred_location
            else 0.0
        )
        score = round(100 * (
            0.5 * skill_score
            + 0.25 * semantic_score
            + 0.15 * experience_score
            + 0.1 * location_score
        ))
        gaps = [
            {"skill": skill, "recommendation": LEARNING_PATHS.get(
                skill, f"Build a small portfolio project using {skill} and document what you learned."
            )}
            for skill in missing
        ]
        results[job.id] = {
            "match_score": max(0, min(100, score)),
            "matched_skills": matched,
            "missing_skills": missing,
            "skill_gaps": gaps,
            "experience_gap_years": max(0, job.experience_years - profile.experience_years),
            "location_match": location_score == 1.0,
            "relevance_score": float(query_similarities[index]),
        }
    return results
