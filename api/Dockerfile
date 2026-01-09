FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libsndfile1 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    curl -LsSf https://astral.sh/uv/install.sh | sh

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN uv pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY *.py .

# Copy assets (ONNX models) into the image for autonomous operation
COPY ../assets ./assets

# Expose API port
EXPOSE 8600

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8600/health || exit 1

# Run application with uvicorn
# Using 1 worker for ONNX models (they handle parallelism internally)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8600", "--workers", "1"]
