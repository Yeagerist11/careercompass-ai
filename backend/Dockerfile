FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY requirements/dev.txt requirements/dev.txt
RUN python -m pip install --no-cache-dir -r requirements/dev.txt
RUN groupadd --system app && useradd --system --gid app app && mkdir -p /app/private_resumes && chown app:app /app/private_resumes
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
