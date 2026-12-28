FROM python:3.12-slim
WORKDIR /task
COPY . /task
CMD ["python3", "tests/verifier.py", "solution"]
