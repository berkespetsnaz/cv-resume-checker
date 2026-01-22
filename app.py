"""Resume vs. job description matcher Flask app.

Features:
- Accepts resume/job description as pasted text or uploaded PDF.
- Uses spaCy semantic similarity to compare meaning rather than just word overlap.
- Extracts skills from a predefined dictionary and reports missing ones.
- Generates short suggestions to improve the resume alignment.
"""

from __future__ import annotations

import io
import os
from dataclasses import dataclass
from typing import Iterable, List, Set, Tuple
from flask import Flask, jsonify, redirect, render_template, request, url_for
import pdfplumber
import spacy

nlp = spacy.load("en_core_web_sm")

app = Flask(__name__)


# Simple skill dictionary; extend as needed.
SKILL_DICTIONARY: Set[str] = {
    "python",
    "java",
    "javascript",
    "typescript",
    "c",
    "c++",
    "cpp",
    "c#",
    "csharp",
    "go",
    "golang",
    "rust",
    "ruby",
    "php",
    "swift",
    "kotlin",
    "scala",
    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "redis",
    "elasticsearch",
    "flask",
    "django",
    "fastapi",
    "express",
    "react",
    "angular",
    "vue",
    "node",
    "nodejs",
    "spring",
    "dotnet",
    ".net",
    "docker",
    "kubernetes",
    "k8s",
    "aws",
    "azure",
    "gcp",
    "jenkins",
    "gitlab",
    "github",
    "terraform",
    "ansible",
    "git",
    "linux",
    "unix",
    "bash",
    "shell",
    "pandas",
    "numpy",
    "tensorflow",
    "pytorch",
    "scikit-learn",
    "sklearn",
    "keras",
    "rest",
    "api",
    "graphql",
    "microservices",
    "agile",
    "scrum",
    "ci/cd",
    "devops",
    "html",
    "css",
    "sass",
    "webpack",
    "gradle",
    "maven",
    "junit",
    "pytest",
    "selenium",
    "jira",
    "confluence",
}


def extract_pdf_text(file_bytes: bytes) -> str:
	"""Extract text from a PDF using pdfplumber."""

	with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
		pages = [page.extract_text() or "" for page in pdf.pages]
	return "\n".join(pages)


def extract_skills(text: str, skill_dict: Iterable[str]) -> Set[str]:
	"""Return skills from dictionary found in text."""

	text_lower = text.lower()
	return {skill for skill in skill_dict if skill in text_lower}


def compute_similarity(resume_text: str, job_text: str) -> float:
	"""Return semantic similarity score using spaCy in the range [0, 1]."""

	
	doc1 = nlp(resume_text[:1000000])  # Limit to 1M chars for performance
	doc2 = nlp(job_text[:1000000])
	
	
	similarity = doc1.similarity(doc2)
	
	return float(similarity)


def analyze(resume_text: str, job_text: str) -> Tuple[float, Set[str], Set[str], Set[str], List[str]]:
	"""Run full analysis and return score, missing skills, resume skills, job skills, suggestions."""

	
	score = compute_similarity(resume_text, job_text)

	resume_skills = extract_skills(resume_text, SKILL_DICTIONARY)
	job_skills = extract_skills(job_text, SKILL_DICTIONARY)
	missing_skills = job_skills - resume_skills

	suggestions: List[str] = []
	if missing_skills:
		suggestions.append(f"Add or highlight: {', '.join(sorted(missing_skills))}")
	if resume_skills:
		suggestions.append(f"Emphasize your experience with: {', '.join(sorted(resume_skills))}")
	if score < 0.5:
		suggestions.append("Consider tailoring bullet points to the job's keywords.")
	elif score < 0.75:
		suggestions.append("Tweak phrasing to better mirror the job description.")
	else:
		suggestions.append("Alignment looks strong; ensure achievements are quantified.")

	return score, missing_skills, resume_skills, job_skills, suggestions


@dataclass
class AnalysisResult:
	match_percent: float
	missing_skills: Set[str]
	resume_skills: Set[str]
	job_skills: Set[str]
	suggestions: List[str]


def _read_text_from_request(field: str, file_field: str) -> str:
	

	text_val = request.form.get(field, "").strip()
	if text_val:
		return text_val

	file = request.files.get(file_field)
	if file and file.filename:
		content = file.read()
		return extract_pdf_text(content)

	return ""


@app.route("/")
def index():
    return render_template("index.html", result=None)
@app.route("/analyze", methods=["POST"])
def analyze_endpoint():
	resume_text = _read_text_from_request("resume_text", "resume_pdf")
	job_text = request.form.get("job_text", "").strip()

	if not job_text:
		return redirect(url_for("index"))

	if not resume_text:
		resume_text = ""

	score, missing_skills, resume_skills, job_skills, suggestions = analyze(resume_text, job_text)

	result = AnalysisResult(
		match_percent=round(score * 100, 2),
		missing_skills=missing_skills,
		resume_skills=resume_skills,
		job_skills=job_skills,
		suggestions=suggestions,
	)

	return render_template("index.html", result=result)


@app.route("/api/analyze", methods=["POST"])
def analyze_api():
	payload = request.get_json(force=True)
	resume_text = payload.get("resume_text", "")
	job_text = payload.get("job_text", "")

	if not resume_text and payload.get("resume_pdf_base64"):
		import base64

		pdf_bytes = base64.b64decode(payload["resume_pdf_base64"])
		resume_text = extract_pdf_text(pdf_bytes)

	score, missing_skills, resume_skills, job_skills, suggestions = analyze(resume_text, job_text)

	return jsonify(
		{
			"match_percent": round(score * 100, 2),
			"missing_skills": sorted(missing_skills),
			"resume_skills": sorted(resume_skills),
			"job_skills": sorted(job_skills),
			"suggestions": suggestions,
		}
	)


if __name__ == "__main__":
	port = int(os.environ.get("PORT", 5000))
	app.run(debug=True, host="0.0.0.0", port=port)
