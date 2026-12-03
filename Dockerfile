FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir fastapi uvicorn scikit-learn numpy pydantic anthropic
COPY app ./app
COPY static ./static
COPY data ./data
ENV ADMIN_TOKEN=change-me
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
