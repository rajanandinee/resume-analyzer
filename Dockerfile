FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000 8501
# API by default; run the UI instead with:  docker run -p 8501:8501 resume-analyzer streamlit run streamlit_app.py --server.address 0.0.0.0
CMD ["uvicorn", "resume_analyzer.api:app", "--host", "0.0.0.0", "--port", "8000"]
