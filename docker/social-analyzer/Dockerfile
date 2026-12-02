FROM node:20-slim

# Install dependencies
RUN apt-get update && apt-get install -y \
  firefox-esr \
  tesseract-ocr \
  git \
  && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Clone Social Analyzer directly into /app
RUN git clone https://github.com/qeeqbox/social-analyzer.git .  && \
  npm install && \
  npm update

# Expose port for web app (optional)
EXPOSE 9005

# Default command - keep container running
CMD ["tail", "-f", "/dev/null"]