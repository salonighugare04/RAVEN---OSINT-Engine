FROM python:3.11-slim

# Install dependencies
RUN apt-get update && apt-get install -y \
  git \
  && rm -rf /var/lib/apt/lists/*

# Clone theHarvester
WORKDIR /app
RUN git clone https://github.com/laramies/theHarvester.git . 

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements/base.txt

# Create output directory
RUN mkdir -p /app/outputs

# ✅ ADD:  Make theHarvester executable from anywhere
RUN chmod +x theHarvester.py
RUN ln -s /app/theHarvester.py /usr/local/bin/theHarvester

WORKDIR /app

# Keep container running
CMD ["tail", "-f", "/dev/null"]