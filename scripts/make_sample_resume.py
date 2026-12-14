"""Generates samples/sample_resume.pdf, a FICTIONAL resume used for demos and tests."""
from pathlib import Path

from fpdf import FPDF

CONTENT = [
    ("title", "Aarav Sharma"),
    ("sub", "Pune, India | aarav.sharma@example.com | +91 98765 43210 | github.com/aarav-sharma"),
    ("h", "EDUCATION"),
    ("p", "B.Tech in Computer Science, Example Institute of Technology, 2022 - 2026 (CGPA 8.6)"),
    ("p", "Coursework: Data Structures and Algorithms, Database Management, Operating Systems, Machine Learning"),
    ("h", "SKILLS"),
    ("p", "Languages: Python, Java, SQL. Backend: FastAPI, Flask, REST APIs, PostgreSQL. Data and ML: pandas, NumPy, scikit-learn. Tools: Git, Docker, Linux."),
    ("h", "EXPERIENCE"),
    ("b2", "Backend Intern, Example Analytics Pvt Ltd (Jun 2025 - Aug 2025)"),
    ("b", "Built 6 FastAPI endpoints serving 2,000 requests per minute with p95 latency under 120 ms"),
    ("b", "Reduced report generation time by 40% by moving heavy SQL aggregations into PostgreSQL views"),
    ("b", "Responsible for containerizing the service with Docker and maintaining the deployment scripts"),
    ("b", "Worked with the data team on dashboards and reporting needs for several internal clients"),
    ("b", "Helped the team fix bugs and improve the quality of the codebase over the internship"),
    ("h", "PROJECTS"),
    ("b2", "Resume Analyzer (FastAPI, Streamlit, PyMuPDF)"),
    ("b", "Designed a scoring engine that rates resumes on skills, structure and impact for different job roles"),
    ("b", "A Streamlit interface lets users upload a PDF and see which skills are matched and which are missing"),
    ("b", "Wrote automated tests and a Docker setup so the project runs the same way on any machine"),
    ("b2", "News Topic Classifier (Python, scikit-learn, NLP)"),
    ("b", "Trained a TF-IDF and logistic regression model reaching 91% accuracy on 20,000 news articles"),
    ("b", "Created a REST API and Docker image to serve predictions to a small web page"),
    ("b", "Compared several classical models and documented the results in a short report"),
    ("b2", "Library Management System (Java, SQL)"),
    ("b", "Implemented book search, issue and return flows backed by a relational database"),
    ("b", "The system was used by the college library during a two week pilot with positive feedback"),
    ("h", "ACHIEVEMENTS"),
    ("p", "Winner, college hackathon 2025 (team of 4). Solved 300+ problems on competitive programming platforms."),
]


def build(path: Path) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    for kind, text in CONTENT:
        if kind == "title":
            pdf.set_font("Helvetica", "B", 20); pdf.cell(0, 10, text, new_x="LMARGIN", new_y="NEXT")
        elif kind == "sub":
            pdf.set_font("Helvetica", "", 10); pdf.cell(0, 5.5, text, new_x="LMARGIN", new_y="NEXT")
        elif kind == "h":
            pdf.ln(3); pdf.set_font("Helvetica", "B", 12); pdf.cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")
        elif kind == "b2":
            pdf.set_font("Helvetica", "B", 10.5); pdf.multi_cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        elif kind == "b":
            pdf.set_font("Helvetica", "", 10.5); pdf.multi_cell(0, 5.5, "- " + text, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font("Helvetica", "", 10.5); pdf.multi_cell(0, 5.5, text, new_x="LMARGIN", new_y="NEXT")
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "samples" / "sample_resume.pdf"
    build(out)
    print("written", out)
