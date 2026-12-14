"""Skill taxonomy and role profiles.

Skills are matched with word boundaries (so "git" does not match "digital" and
"sql" does not match "mysql") and through aliases (so "ML" counts as
"machine learning"). Every role lists weighted required skills and a few
nice-to-have ones; weights are an editable, transparent heuristic, not a
trained model.
"""
from __future__ import annotations

import re
from typing import Dict, List, Set

# canonical name -> (category, aliases)
SKILLS: Dict[str, tuple] = {
    # Languages
    "python": ("Languages", ["python3"]),
    "java": ("Languages", []),
    "javascript": ("Languages", ["js", "es6", "ecmascript"]),
    "typescript": ("Languages", []),
    "c++": ("Languages", ["cpp"]),
    "c#": ("Languages", ["csharp"]),
    "golang": ("Languages", []),
    "rust": ("Languages", []),
    "kotlin": ("Languages", []),
    "php": ("Languages", []),
    "bash": ("Languages", ["shell scripting", "shell script"]),
    # Web
    "html": ("Web", ["html5"]),
    "css": ("Web", ["css3"]),
    "react": ("Web", ["react.js", "reactjs"]),
    "angular": ("Web", ["angularjs"]),
    "vue": ("Web", ["vue.js", "vuejs"]),
    "next.js": ("Web", ["nextjs"]),
    "node.js": ("Web", ["nodejs", "node js"]),
    "express.js": ("Web", ["expressjs"]),
    "fastapi": ("Web", []),
    "flask": ("Web", []),
    "django": ("Web", []),
    "spring boot": ("Web", ["springboot"]),
    "rest api": ("Web", ["rest apis", "restful", "restful api", "restful apis"]),
    "graphql": ("Web", []),
    "tailwind": ("Web", ["tailwindcss", "tailwind css"]),
    # Databases
    "sql": ("Databases", []),
    "mysql": ("Databases", []),
    "postgresql": ("Databases", ["postgres"]),
    "mongodb": ("Databases", ["mongo"]),
    "redis": ("Databases", []),
    "nosql": ("Databases", []),
    "firebase": ("Databases", []),
    # Data / ML
    "machine learning": ("Data & ML", ["ml"]),
    "deep learning": ("Data & ML", ["neural networks", "neural network"]),
    "nlp": ("Data & ML", ["natural language processing"]),
    "computer vision": ("Data & ML", ["opencv"]),
    "pandas": ("Data & ML", []),
    "numpy": ("Data & ML", []),
    "scikit-learn": ("Data & ML", ["sklearn", "scikit learn"]),
    "tensorflow": ("Data & ML", []),
    "pytorch": ("Data & ML", ["torch"]),
    "keras": ("Data & ML", []),
    "llm": ("Data & ML", ["llms", "large language models", "large language model", "generative ai", "genai"]),
    "rag": ("Data & ML", ["retrieval augmented generation", "retrieval-augmented generation"]),
    "data visualization": ("Data & ML", ["matplotlib", "seaborn", "power bi", "tableau", "plotly"]),
    "statistics": ("Data & ML", ["statistical analysis", "hypothesis testing"]),
    "feature engineering": ("Data & ML", []),
    "apache spark": ("Data & ML", ["pyspark"]),
    "etl": ("Data & ML", ["data pipelines", "data pipeline"]),
    # DevOps / Cloud
    "docker": ("DevOps & Cloud", []),
    "kubernetes": ("DevOps & Cloud", ["k8s"]),
    "aws": ("DevOps & Cloud", ["amazon web services"]),
    "azure": ("DevOps & Cloud", []),
    "gcp": ("DevOps & Cloud", ["google cloud"]),
    "ci/cd": ("DevOps & Cloud", ["cicd", "github actions", "jenkins", "gitlab ci"]),
    "linux": ("DevOps & Cloud", ["unix"]),
    "terraform": ("DevOps & Cloud", []),
    # CS fundamentals & tools
    "data structures": ("CS Fundamentals", ["dsa", "data structures and algorithms", "algorithms"]),
    "oop": ("CS Fundamentals", ["object oriented", "object-oriented"]),
    "system design": ("CS Fundamentals", ["low level design", "high level design"]),
    "operating systems": ("CS Fundamentals", []),
    "dbms": ("CS Fundamentals", ["database management"]),
    "git": ("Tools", ["github", "gitlab"]),
    "postman": ("Tools", []),
    "jira": ("Tools", []),
    "agile": ("Tools", ["scrum"]),
    "unit testing": ("Tools", ["unit tests", "unit test", "automated tests", "automated testing", "pytest", "unittest", "junit", "jest", "test-driven", "tdd"]),
}

# role -> {"required": {skill: weight}, "nice": [skills], "description": str}
ROLES: Dict[str, dict] = {
    "Software Engineer": {
        "required": {"data structures": 3, "python": 2, "java": 2, "oop": 2, "sql": 2, "git": 2, "system design": 1},
        "nice": ["docker", "rest api", "unit testing", "linux"],
        "description": "General software development with strong fundamentals.",
    },
    "Backend Developer": {
        "required": {"python": 3, "rest api": 3, "sql": 3, "fastapi": 2, "docker": 2, "git": 2, "postgresql": 1},
        "nice": ["redis", "aws", "ci/cd", "unit testing", "node.js", "django", "flask"],
        "description": "APIs, databases and services.",
    },
    "Frontend Developer": {
        "required": {"javascript": 3, "react": 3, "html": 2, "css": 2, "git": 2, "rest api": 1},
        "nice": ["typescript", "next.js", "tailwind", "unit testing"],
        "description": "User interfaces and client-side applications.",
    },
    "Full Stack Developer": {
        "required": {"javascript": 2, "react": 2, "node.js": 2, "sql": 2, "rest api": 2, "git": 2, "docker": 1},
        "nice": ["typescript", "mongodb", "aws", "ci/cd", "fastapi"],
        "description": "End-to-end web applications.",
    },
    "Data Scientist": {
        "required": {"python": 3, "machine learning": 3, "pandas": 2, "statistics": 2, "sql": 2, "scikit-learn": 2, "data visualization": 1},
        "nice": ["deep learning", "nlp", "numpy", "feature engineering", "apache spark"],
        "description": "Modelling, experimentation and insight from data.",
    },
    "Data Analyst": {
        "required": {"sql": 3, "python": 2, "data visualization": 3, "pandas": 2, "statistics": 2},
        "nice": ["numpy", "etl", "git", "agile"],
        "description": "Reporting, dashboards and business analysis.",
    },
    "ML Engineer": {
        "required": {"python": 3, "machine learning": 3, "deep learning": 2, "pytorch": 2, "docker": 2, "git": 1},
        "nice": ["tensorflow", "nlp", "kubernetes", "aws", "ci/cd", "llm", "rag"],
        "description": "Training, serving and productionising ML models.",
    },
    "AI / LLM Engineer": {
        "required": {"python": 3, "llm": 3, "nlp": 2, "rag": 2, "rest api": 2, "git": 1},
        "nice": ["fastapi", "docker", "pytorch", "machine learning", "aws"],
        "description": "Building products on large language models.",
    },
    "DevOps Engineer": {
        "required": {"docker": 3, "kubernetes": 2, "ci/cd": 3, "linux": 2, "aws": 2, "git": 2, "terraform": 1},
        "nice": ["python", "bash", "azure", "gcp"],
        "description": "Infrastructure, delivery pipelines and reliability.",
    },
}

DEFAULT_ROLE = "Software Engineer"


def _pattern(term: str) -> re.Pattern:
    # lookarounds instead of \b so terms like "c++", "c#", "node.js", "ci/cd" work
    return re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(term) + r"(?![A-Za-z0-9+#])", re.IGNORECASE)


_PATTERNS: Dict[str, List[re.Pattern]] = {
    skill: [_pattern(t) for t in [skill, *aliases]] for skill, (_cat, aliases) in SKILLS.items()
}


def find_skills(text: str) -> Dict[str, int]:
    """Return {canonical_skill: mention_count} for every taxonomy skill found."""
    found: Dict[str, int] = {}
    for skill, patterns in _PATTERNS.items():
        count = sum(len(p.findall(text)) for p in patterns)
        if count:
            found[skill] = count
    return found


def skill_category(skill: str) -> str:
    return SKILLS.get(skill, ("Other", []))[0]


def role_names() -> List[str]:
    return list(ROLES.keys())


def role_fit(found: Set[str], role: str) -> dict:
    """Weighted coverage of a role's required (80%) and nice-to-have (20%) skills."""
    profile = ROLES[role]
    req = profile["required"]
    total_w = sum(req.values())
    got_w = sum(w for s, w in req.items() if s in found)
    nice = profile["nice"]
    nice_cov = (sum(1 for s in nice if s in found) / len(nice)) if nice else 0.0
    score = round(100 * (0.8 * (got_w / total_w) + 0.2 * nice_cov))
    missing = sorted((s for s in req if s not in found), key=lambda s: -req[s])
    return {
        "role": role,
        "fit": score,
        "matched": sorted((s for s in req if s in found), key=lambda s: -req[s]),
        "missing_required": missing,
        "missing_nice": [s for s in nice if s not in found],
    }
