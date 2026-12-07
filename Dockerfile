FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir --no-build-isolation .

EXPOSE 9088
ENTRYPOINT ["bazaar-intel"]
CMD ["mcp-http", "--host", "0.0.0.0", "--port", "9088"]
