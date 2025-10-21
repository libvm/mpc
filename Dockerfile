FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir torch==2.2.0+cpu torchvision --extra-index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir requests flask

WORKDIR /app
COPY . /app
ENV PYTHONUNBUFFERED=1