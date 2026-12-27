FROM python:3.12-slim
WORKDIR /app
COPY . .
EXPOSE 8101 8102
CMD ["python", "studio_ctl.py", "--host", "0.0.0.0", "--data-dir", "/data"]
