FROM python:3.13-slim
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.2 Flask==3.1.0
