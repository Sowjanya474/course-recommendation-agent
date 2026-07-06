import json
import os
import re
from pathlib import Path

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover - optional dependency
    load_dotenv = None

try:
    import requests
except Exception:  # pragma: no cover - optional dependency
    requests = None

ROOT = Path(__file__).resolve().parent
COURSES_PATH = ROOT / "courses.json"
STUDENTS_PATH = ROOT / "students.json"
OUTPUT_PATH = ROOT / "outputs" / "recommendations.json"


def load_environment() -> None:
    if load_dotenv is not None:
        load_dotenv(ROOT / ".env")
    else:
        env_path = ROOT / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_environment()


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def build_prerequisite_map(courses):
    return {course["course"]: course.get("prerequisites", []) for course in courses}


def compute_depth(course_name: str, prereq_map: dict, cache: dict) -> int:
    if course_name in cache:
        return cache[course_name]
    prereqs = prereq_map.get(course_name, [])
    if not prereqs:
        cache[course_name] = 0
        return 0
    depth = 1 + max(compute_depth(prereq, prereq_map, cache) for prereq in prereqs)
    cache[course_name] = depth
    return depth


def build_reason(course: dict, student: dict) -> str:
    student_skills = {skill.lower() for skill in student.get("skills", [])}
    course_skills = {skill.lower() for skill in course.get("skills", [])}
    goal = student.get("goal", "").strip()
    goal_lower = goal.lower()

    if student_skills & course_skills:
        overlap = sorted(student_skills & course_skills)[0]
        return f"Builds on your existing skill in {overlap}."
    if any(keyword in goal_lower for keyword in ["data", "analyst", "machine", "ai", "engineer", "learning"]):
        cleaned_goal = goal
        if cleaned_goal.lower().startswith("become "):
            cleaned_goal = cleaned_goal[7:]
        if cleaned_goal.lower().startswith("learn "):
            cleaned_goal = cleaned_goal[6:]
        if cleaned_goal.lower().startswith("work in "):
            cleaned_goal = cleaned_goal[8:]
        return f"Supports your goal of working toward {cleaned_goal}."
    return "Introduces a core concept that prepares you for more advanced topics."


def score_course(course: dict, student: dict, prereq_map: dict, completed_courses: set) -> int:
    course_name = course["course"].lower()
    skills = {skill.lower() for skill in course.get("skills", [])}
    student_skills = {skill.lower() for skill in student.get("skills", [])}
    goal = student.get("goal", "").lower()

    score = 0
    if student_skills & skills:
        score += 4
    if any(keyword in goal for keyword in ["data", "analyst", "machine", "ai", "engineer", "learning"]):
        if any(keyword in course_name for keyword in ["data", "python", "machine", "learning", "sql"]):
            score += 2
    if any(keyword in course_name for keyword in ["python", "statistics", "sql"]):
        score += 1

    prereqs = prereq_map.get(course["course"], [])
    if not prereqs:
        score += 1
    elif all(prereq in completed_courses for prereq in prereqs):
        score += 2
    else:
        score -= 1

    return score


def generate_fallback_learning_path(student: dict, courses: list) -> list:
    prereq_map = build_prerequisite_map(courses)
    depth_cache = {}
    for course in courses:
        compute_depth(course["course"], prereq_map, depth_cache)

    learning_path = []
    completed_courses = set()
    remaining = courses[:]

    while remaining and len(learning_path) < 4:
        eligible_courses = []
        for course in remaining:
            prereqs = prereq_map.get(course["course"], [])
            if all(prereq in completed_courses for prereq in prereqs):
                eligible_courses.append(course)

        if not eligible_courses:
            eligible_courses = remaining

        chosen_course = max(
            eligible_courses,
            key=lambda course: (
                score_course(course, student, prereq_map, completed_courses),
                -depth_cache.get(course["course"], 0),
                course["course"],
            ),
        )
        learning_path.append(
            {
                "course": chosen_course["course"],
                "reason": build_reason(chosen_course, student),
            }
        )
        completed_courses.add(chosen_course["course"])
        remaining.remove(chosen_course)

    return learning_path


def generate_with_llm(student: dict, courses: list) -> dict | None:
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key or requests is None:
        return None

    model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    prompt = (
        "You are an educational career advisor. "
        "Recommend an ordered learning path for this student. "
        f"Student: {json.dumps(student)}\n"
        f"Courses: {json.dumps(courses)}\n"
        "Return valid JSON in this shape: {\"student\": \"name\", \"learning_path\": [{\"course\": \"Course Name\", \"reason\": \"Why this fits\"}]}."
    )

    payload = {
        "model": model,
        "messages": [{"role": "system", "content": "You provide concise educational recommendations."}, {"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        cleaned = re.sub(r"```json|```", "", content).strip()
        parsed = json.loads(cleaned)
        return parsed
    except Exception:
        return None


def generate_recommendations(student: dict, courses: list) -> dict:
    llm_result = generate_with_llm(student, courses)
    if isinstance(llm_result, dict) and isinstance(llm_result.get("learning_path"), list):
        return {"student": student.get("name", "Student"), "learning_path": llm_result["learning_path"]}

    fallback = generate_fallback_learning_path(student, courses)
    return {"student": student.get("name", "Student"), "learning_path": fallback}


def main() -> None:
    courses = load_json(COURSES_PATH)
    students = load_json(STUDENTS_PATH)

    recommendations = [generate_recommendations(student, courses) for student in students]
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps({"students": recommendations}, indent=2), encoding="utf-8")

    print(f"Generated recommendations for {len(recommendations)} students.")
    print(f"Output saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
