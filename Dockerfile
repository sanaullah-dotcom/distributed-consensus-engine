FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p logs
RUN mkdir -p keys

CMD ["python", "src/node.py"]