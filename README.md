# Resume Matcher

A Flask web app that analyzes how well a resume matches a job description.

## Features

- Calculates semantic similarity score between resume and job description
- Identifies required skills, matched skills, and missing skills
- Provides suggestions to improve resume alignment
- Supports text input or PDF upload

## Installation

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## Usage

```bash
python app.py
```

Open http://localhost:5000 in your browser.

## API Endpoint

POST to `/api/analyze` with JSON:

```json
{
  "resume_text": "your resume text",
  "job_text": "job description text"
}
```

Returns match score, skills analysis, and suggestions.
