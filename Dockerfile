FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "mcp>=2,<3"
COPY humans_mcp.py .
RUN useradd --create-home app
USER app
CMD ["python", "humans_mcp.py", "--http"]
