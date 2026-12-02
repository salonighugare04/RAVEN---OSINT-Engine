FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
  git \
  chromium \
  chromium-driver \
  ca-certificates \
  && rm -rf /var/lib/apt/lists/*

# Install GHunt
WORKDIR /app
RUN pip install --no-cache-dir ghunt

# Create necessary directories
RUN mkdir -p /app/outputs && chmod 777 /app/outputs
RUN mkdir -p /root/.config/ghunt && chmod 777 /root/.config/ghunt

# Verify installation
RUN ghunt --help

# Set environment
ENV PYTHONUNBUFFERED=1

# Default command
CMD ["tail", "-f", "/dev/null"]