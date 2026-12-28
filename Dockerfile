FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GC_CONTAINER=1
RUN mkdir -p /app/data && touch /app/data/.init && chown 10001:10001 /app/data
COPY --chown=10001:10001 server.py workshop.py access.py extensions.py model_store.py engine.py public_sites.py sources.py feed.py edition.txt sample.json /app/
COPY --chown=10001:10001 static/ /app/static/
USER 10001:10001
EXPOSE 8768
HEALTHCHECK --interval=30s --timeout=6s --retries=3 CMD ["python","-c","import http.client; c=http.client.HTTPConnection('127.0.0.1',8768,timeout=4); c.request('GET','/'); assert c.getresponse().status==200"]
CMD ["python","-X","utf8","server.py","--no-browser"]