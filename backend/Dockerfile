FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
RUN groupadd --system app && useradd --system --gid app app && mkdir -p /app/private_resumes && chown app:app /app/private_resumes
COPY requirements/runtime.txt requirements/runtime.txt
RUN python -m pip install --no-cache-dir -r requirements/runtime.txt

FROM base AS production
COPY --chown=app:app manage.py ./
COPY --chown=app:app config config
COPY --chown=app:app apps apps
COPY --chown=app:app ml ml
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60"]

FROM base AS development
COPY requirements/dev.txt requirements/dev.txt
RUN python -m pip install --no-cache-dir -r requirements/dev.txt
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
