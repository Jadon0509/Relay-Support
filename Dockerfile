FROM node:22-slim AS ui
WORKDIR /web
COPY desk.jsx index.html ./
RUN npm install --no-audit --no-fund react@18.3.1 react-dom@18.3.1 esbuild@0.25.12 && ./node_modules/.bin/esbuild desk.jsx --bundle --define:DEMO=false --minify --outfile=public/bundle.js && cp index.html public/
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.141.1 uvicorn==0.52.1 && useradd -m -u 10001 demo && mkdir /data && chown demo /data
ENV RELAY_DB=/data/relay.db PYTHONDONTWRITEBYTECODE=1
COPY --from=ui /web/public ./public
COPY api.py relay.py ./
USER demo
EXPOSE 8000
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
