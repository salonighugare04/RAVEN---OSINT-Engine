FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
  ca-certificates \
  curl \
  && rm -rf /var/lib/apt/lists/*

# Install Holehe
RUN pip install --no-cache-dir holehe

# Create app directory
WORKDIR /app
RUN mkdir -p /app/outputs && chmod 777 /app/outputs

# Create wrapper script that forces JSON output
RUN echo '#!/bin/bash\n\
  set -e\n\
  EMAIL=$1\n\
  OUTPUT_FILE="/app/outputs/holehe_${EMAIL//[^a-zA-Z0-9]/_}_$(date +%s).json"\n\
  holehe "$EMAIL" --json "$OUTPUT_FILE" 2>/app/outputs/error.log\n\
  cat "$OUTPUT_FILE"\n\
  ' > /usr/local/bin/holehe-wrapper.sh && chmod +x /usr/local/bin/holehe-wrapper.sh

# Verify installation
RUN holehe --help

ENV PYTHONUNBUFFERED=1

CMD ["tail", "-f", "/dev/null"]