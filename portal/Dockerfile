FROM python:3.13-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data PORT=8080
RUN apk upgrade --no-cache && python -m pip uninstall -y pip \
 && addgroup -S -g 10001 app && adduser -S -u 10001 -G app -H app \
 && mkdir -p /data /app/static /app/seed && chown app:app /data
WORKDIR /app
COPY server.py /app/server.py
COPY media.json /app/seed/media.json
COPY index.html style.css extra.css app.js theme.js admin.html admin.css admin.js /app/static/
USER 10001
VOLUME /data
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=2)"
CMD ["python","/app/server.py"]
