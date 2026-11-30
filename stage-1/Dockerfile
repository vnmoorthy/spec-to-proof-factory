FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt

COPY app ./app
RUN python -m compileall -q app && useradd --system --no-create-home service
USER service

EXPOSE 8080
CMD ["python", "-m", "app.server"]
