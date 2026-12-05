FROM python:3.12-slim
WORKDIR /app
COPY recursiveai /app/recursiveai
RUN useradd --create-home --uid 10001 researcher && mkdir /data && chown 10001:10001 /data
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["python","-m","recursiveai","--db","/data/research.db"]
CMD ["list"]
