FROM python:3.13.1-slim
WORKDIR /app
COPY src/ ./src/
COPY data/ ./data/
CMD ["python", "-m", "src.bond_engine"]

