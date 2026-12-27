FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    TIMESHEET_LISTEN=0.0.0.0 TIMESHEET_DB=/data/timesheet.db TIMESHEET_BACKUP_DAYS=7
WORKDIR /app
COPY app.py pdf.py calendars.py index.html login.html ./
# Some servers create files that only their owner can read
RUN chmod 644 /app/*
EXPOSE 8765
CMD ["python", "app.py"]
