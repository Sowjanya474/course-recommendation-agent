# Course Recommendation Agent

## Project Overview

This project is a simple AI-assisted course recommendation agent. It reads student profiles and a course catalogue, then generates a structured learning path for each student based on their background, skills, and career goal.

## Features

- Loads student profiles from JSON
- Loads a course catalogue with prerequisites from JSON
- Generates ordered learning paths for multiple students
- Uses an LLM when a Groq or OpenAI API key is available
- Falls back to a deterministic rule-based strategy when no API key is available
- Saves recommendations in a JSON output file for easy review

## Project Structure

- app.py – main application logic
- courses.json – course catalogue and prerequisite relationships
- students.json – sample student profiles
- outputs/recommendations.json – generated recommendations
- requirements.txt – Python dependencies
- .env – local environment file for API keys (ignored by Git)
- README.md – setup and usage instructions

## Installation

1. Create and activate a virtual environment
   - Windows: `venv\Scripts\activate`
   - macOS/Linux: `source venv/bin/activate`
2. Install the required dependencies:
   - `pip install -r requirements.txt`
3. Optionally create a `.env` file with an API key
   - `GROQ_API_KEY=your_key_here`

## Environment Variables

The app supports an optional API key for LLM-based recommendations.

- `GROQ_API_KEY` for Groq
- `OPENAI_API_KEY` for OpenAI

If no key is provided, the app still works using its built-in fallback logic.

## How to Run

```bash
python app.py
```

The script will create or update the file `outputs/recommendations.json`.

## Sample Input

Example student profile:

```json
{
  "name": "Alice",
  "background": "BSc Computer Science",
  "skills": ["python"],
  "goal": "Become ML Engineer"
}
```

Example course entry:

```json
{
  "course": "Machine Learning",
  "skills": ["python", "statistics", "machine learning"],
  "prerequisites": ["Data Structures", "Statistics for Data Science"]
}
```

## Sample Output

Example generated output:

```json
{
  "student": "Alice",
  "learning_path": [
    {
      "course": "Python Basics",
      "reason": "Builds on your existing skill in python."
    },
    {
      "course": "Data Structures",
      "reason": "Builds on your existing skill in python."
    }
  ]
}
```

## Design Decisions

- Used JSON files instead of a database to keep the project simple and easy to run.
- Implemented a rule-based fallback so the agent still works without an API key.
- Chose an LLM only when an API key is available for richer recommendations.
- Prioritized a working end-to-end solution over advanced personalization.

## Tradeoffs

- The solution is lightweight and easy to understand, but it does not yet offer deep personalization.
- The fallback logic is deterministic and transparent, though less expressive than LLM-generated advice.
- The current implementation focuses on clarity and reproducibility rather than a full production-grade learning platform.

## Limitations

- The heuristic fallback is lightweight and does not replace a full personalized learning system.
- LLM output depends on API availability and network access.
- The current version uses static JSON data rather than a connected database.

## Future Improvements

- Add a simple CLI for selecting a single student or course set
- Add logging for debugging and monitoring
- Validate malformed JSON input before processing
- Support exporting recommendations as CSV as well as JSON
- Add embeddings or semantic matching for more advanced personalization
