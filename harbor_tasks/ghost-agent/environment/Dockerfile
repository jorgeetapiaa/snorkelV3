FROM python:3.13-slim-bookworm

RUN pip install --no-cache-dir \
    numpy==2.1.1

# Create application directory
RUN mkdir -p /app/output

WORKDIR /app

# Copy word lists to container
COPY wordlist.txt /app/wordlist.txt
COPY unoptimized_even_words.txt /app/unoptimized_even_words.txt
COPY optimized_even_words.txt /app/optimized_even_words.txt
COPY five-plus-unoptimized-even-words.txt /app/five-plus-unoptimized-even-words.txt
COPY five-plus-optimized-even-words.txt /app/five-plus-optimized-even-words.txt

