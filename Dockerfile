FROM python:3.12-slim

# We haven't used any Linux packages for this project.

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install -r requirements.txt

COPY . .

RUN chmod +x src/reqtainer.sh

ENTRYPOINT ["src/reqtainer.sh"]
CMD ["--help"]
