FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir flask==3.0.3 gunicorn==22.0.0 pymysql==1.1.1 cryptography==42.0.8 prometheus-client==0.20.0
COPY app.py .
USER nobody
# 1 worker + hilos: las métricas quedan en un solo proceso
CMD ["gunicorn", "-b", "0.0.0.0:5000", "-w", "1", "--threads", "4", "app:app"]
