# 1. Use an official, lightweight Python runtime as a parent image
FROM python:3.11-slim

# 2. Prevent Python from writing .pyc files and buffering stdout (crucial for clean Docker logs)
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Set the working directory inside the container
WORKDIR /app

# 4. Install system dependencies required to build postgres connection tools (psycopg2)
RUN apt-get update \
    && apt-get install -y libpq-dev gcc \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 5. Copy the requirements file first to take advantage of Docker's caching mechanism
COPY requirements.txt .

# 6. Install the Python packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copy the rest of your scraper code into the container
COPY . .

# 8. Set the default command to execute your task runner loop when the container starts
CMD ["python", "main.py"]