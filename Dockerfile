FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependencies list
COPY pyproject.toml /app/

# Install dependencies using uv
RUN uv pip install --system --no-cache-dir .

# Copy application code
COPY app/ /app/app/

# Run the application
CMD ["python", "-m", "app.main"]
