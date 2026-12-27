# nginx that runs as a normal user (uid 101) and listens on 8080, not 80.
FROM nginx/nginx-unprivileged:1.30-alpine-slim
# Install the newest security fixes, then go back to the normal user.
USER root
RUN apk upgrade --no-cache
USER 101
ENV BACKEND_HOST=backend \
    NGINX_ENVSUBST_FILTER=BACKEND_HOST
COPY templates/ /etc/nginx/templates/
COPY public/ /usr/share/nginx/html/
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/healthz"]
