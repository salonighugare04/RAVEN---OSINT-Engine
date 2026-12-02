FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
  ca-certificates \
  curl \
  git \
  && rm -rf /var/lib/apt/lists/*

# Install Maigret
RUN pip install --no-cache-dir maigret

# Create app directory
WORKDIR /app
RUN mkdir -p /app/outputs && chmod 777 /app/outputs

# Create wrapper for JSON output
RUN echo '#!/bin/bash\n\
  set -e\n\
  USERNAME=$1\n\
  TIMEOUT=${2:-30}\n\
  OUTPUT_FILE="/app/outputs/maigret_${USERNAME}_$(date +%s).json"\n\
  maigret "$USERNAME" --json "$OUTPUT_FILE" --timeout "$TIMEOUT" 2>/app/outputs/error.log\n\
  cat "$OUTPUT_FILE"\n\
  ' > /usr/local/bin/maigret-wrapper.sh && chmod +x /usr/local/bin/maigret-wrapper.sh

# Verify installation
RUN maigret --version

ENV PYTHONUNBUFFERED=1

CMD ["tail", "-f", "/dev/null"]