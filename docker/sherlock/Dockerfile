FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
  ca-certificates \
  curl \
  && rm -rf /var/lib/apt/lists/*

# Install Sherlock from PyPI
RUN pip install --no-cache-dir sherlock-project

# Create app directory and outputs
WORKDIR /app
RUN mkdir -p /app/outputs && chmod 777 /app/outputs

# Create a wrapper script for better error handling
RUN echo '#!/bin/bash\n\
  set -e\n\
  sherlock "$@" 2>/app/outputs/error.log || echo "Sherlock failed" > /app/outputs/error.log\n\
  ' >/usr/local/bin/sherlock-wrapper.sh && chmod +x /usr/local/bin/sherlock-wrapper.sh

# Verify installation
RUN sherlock --version

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Default command (keep container alive)
CMD ["tail", "-f", "/dev/null"]