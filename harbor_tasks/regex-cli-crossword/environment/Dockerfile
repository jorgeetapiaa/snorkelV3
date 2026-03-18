FROM python:3.13-slim-bookworm

WORKDIR /app

# Install PyYAML (required by crossword_cli.py to load board.yaml)
RUN pip install --no-cache-dir PyYAML==6.0.1

# Copy board data files
RUN mkdir -p /app/data/regex-crossword-board
COPY data/regex-crossword-board/board.yaml /app/data/regex-crossword-board/board.yaml
COPY data/regex-crossword-board/board2.yaml /app/data/regex-crossword-board/board2.yaml

# Verify board files exist and are valid YAML
RUN python -c "import yaml; yaml.safe_load(open('/app/data/regex-crossword-board/board.yaml'))"
RUN python -c "import yaml; yaml.safe_load(open('/app/data/regex-crossword-board/board2.yaml'))"
