FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir -r requirements-dev.txt

COPY manage.py .
COPY pyproject.toml .
COPY config/ config/
COPY apps/ apps/
COPY templates/ templates/

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]