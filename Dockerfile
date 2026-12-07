FROM python:3.12-slim

LABEL io.modelcontextprotocol.server.name="io.github.pjrpjr/bazaar-intel-predator"

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

RUN printf '#!/bin/sh\nexec python3 -m bazaar_intel.cli "$@"\n' > /usr/local/bin/bazaar-intel && chmod +x /usr/local/bin/bazaar-intel

EXPOSE 9088
ENTRYPOINT ["bazaar-intel"]
CMD ["mcp-stdio"]
