FROM python:3.12.10-slim-bookworm AS api
WORKDIR /srv
COPY finhance-backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini ./
COPY migrations/ migrations/
COPY finhance-backend/ finhance-backend/
ENV PYTHONPATH=/srv/finhance-backend
CMD ["sh","-ec","alembic upgrade head && cd finhance-backend && exec python -m uvicorn main:app --host 0.0.0.0 --port $BACKEND_PORT"]

FROM node:24.11.1-bookworm-slim AS web
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG FINHANCE_API_URL
ENV FINHANCE_API_URL=$FINHANCE_API_URL NEXT_TELEMETRY_DISABLED=1
RUN npm run build
ENV NODE_ENV=production
CMD ["npm","run","start","--","--hostname","0.0.0.0"]
