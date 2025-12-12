FROM python:3.13-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl tmux asciinema \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir torch==2.6.0 transformers==4.46.3 numpy==2.1.3 huggingface_hub==0.26.3

RUN python -c "from transformers import AutoTokenizer, AutoModelForCausalLM; \
    AutoTokenizer.from_pretrained('gpt2'); \
    AutoModelForCausalLM.from_pretrained('gpt2')" && \
    mkdir -p /app/gpt2 && \
    python -c "from transformers import AutoTokenizer, AutoModelForCausalLM; \
    AutoTokenizer.from_pretrained('gpt2').save_pretrained('/app/gpt2'); \
    AutoModelForCausalLM.from_pretrained('gpt2').save_pretrained('/app/gpt2')"

RUN echo "input,output\napple,galaxy\nchair,mountain\nbook,thunder\nwater,pencil\ncloud,hammer" > /app/train_pairs.csv

WORKDIR /app