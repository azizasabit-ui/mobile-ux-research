FROM python:3.11.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Reproduces metrics, statistics, figures and consistency checks (see run_all.py)
CMD ["python", "run_all.py"]
