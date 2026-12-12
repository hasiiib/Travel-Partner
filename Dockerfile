FROM node:22-alpine AS frontend-assets
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --omit=dev
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=frontend-assets /frontend/node_modules/leaflet/dist/ /workspace/app/static/vendor/leaflet/
COPY --from=frontend-assets /frontend/node_modules/leaflet/LICENSE /workspace/app/static/vendor/leaflet/LICENSE
EXPOSE 5000
CMD ["python", "run.py"]
