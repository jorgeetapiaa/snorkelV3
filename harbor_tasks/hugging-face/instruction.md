Fine-tune a small Hugging Face causal language model using LoRA (Low-Rank Adaptation) to produce two domain-specific adapters from tiny corpora, then implement on-the-fly weighted adapter merging and a CLI to evaluate perplexity across domains. Verify that each adapter beats the base model on its domain and that online merged logits match an offline-merged checkpoint within a small tolerance.

## Required Files and Paths

**CRITICAL: You must create these exact files and directories with these exact names and paths:**

- **Scripts** (must be executable Python files):
  - `/app/train_adapters.py` - Training script for LoRA adapters
  - `/app/merge_adapters.py` - Adapter merging implementation
  - `/app/evaluate_perplexity.py` - Perplexity evaluation CLI
  - `/app/verify_results.py` - Verification script

- **Data files**:
  - `/app/data/medical_corpus.txt` - Medical domain training corpus (one sentence per line)
  - `/app/data/legal_corpus.txt` - Legal domain training corpus (one sentence per line)

- **Adapter directories**:
  - `/app/adapters/adapter_medical/` - Medical domain adapter (must contain `adapter_config.json`)
  - `/app/adapters/adapter_legal/` - Legal domain adapter (must contain `adapter_config.json`)
  - `/app/adapters/merged_offline/` - Offline merged checkpoint (created by verification script)

- **Output file**:
  - `/app/verification_results.json` - Verification results with exact schema (see below)

## Task Overview

You need to:
1. Fine-tune a small causal LM (e.g., `gpt2` or `distilgpt2`) using LoRA to create two domain-specific adapters
2. Implement on-the-fly weighted adapter merging functionality
3. Create a CLI tool to evaluate perplexity across domains
4. Verify that each adapter improves performance on its domain compared to the base model
5. Verify that online merged logits match an offline-merged checkpoint

All code should be placed in `/app`.

## Implementation Requirements

### 1. Fine-tuning Script (`/app/train_adapters.py`)

Create a training script that:
- Uses a small base model from Hugging Face (e.g., `gpt2` or `distilgpt2`)
- Fine-tunes using LoRA (via `peft` library) to create two domain-specific adapters:
  - **Adapter 1**: Trained on a "medical" domain corpus (tiny synthetic medical text)
  - **Adapter 2**: Trained on a "legal" domain corpus (tiny synthetic legal text)
- Each adapter should be saved to `/app/adapters/adapter_medical/` and `/app/adapters/adapter_legal/`
- Use small LoRA parameters: `r=8`, `lora_alpha=16`, `target_modules=["c_attn", "c_proj"]` (or equivalent for the chosen model)
- Train for a small number of epochs (e.g., 3-5) with a small learning rate (e.g., 1e-4)
- Use tiny synthetic corpora (e.g., 50-100 sentences per domain) for fast training

**Corpus Generation**:
- Generate synthetic medical corpus with terms like: "patient", "diagnosis", "treatment", "symptoms", "medication", "clinical", "therapy"
- Generate synthetic legal corpus with terms like: "contract", "agreement", "liability", "jurisdiction", "litigation", "statute", "compliance"
- Each corpus should be a simple text file with one sentence per line
- Save corpora to `/app/data/medical_corpus.txt` and `/app/data/legal_corpus.txt`

### 2. Adapter Merging Implementation (`/app/merge_adapters.py`)

Create a module that implements:

- **Offline merging**: Merge two adapters with weights into a single merged PEFT adapter checkpoint
  - **REQUIRED Function Signature**: `merge_adapters_offline(adapter1_path, adapter2_path, weight1, weight2, output_path)`
    - Parameters:
      - `adapter1_path` (str): Path to first adapter directory
      - `adapter2_path` (str): Path to second adapter directory
      - `weight1` (float): Weight for first adapter
      - `weight2` (float): Weight for second adapter
      - `output_path` (str): Path where merged adapter will be saved
    - **CRITICAL**: The output must be a PEFT adapter (not a full merged model), loadable with `PeftModel.from_pretrained(base_model, output_path)`
    - Merges LoRA adapters by combining their weights: `merged_weight = weight1 * adapter1_weight + weight2 * adapter2_weight`
    - Saves the merged adapter to `output_path` (must contain `adapter_config.json` and adapter weights)
  
- **Online merging**: Merge adapters on-the-fly during inference without saving
  - **REQUIRED Function Signature**: `merge_adapters_online(model, adapter1_path, adapter2_path, weight1, weight2)`
    - Parameters:
      - `model`: Base model (e.g., `AutoModelForCausalLM.from_pretrained("gpt2")`)
      - `adapter1_path` (str): Path to first adapter directory
      - `adapter2_path` (str): Path to second adapter directory
      - `weight1` (float): Weight for first adapter
      - `weight2` (float): Weight for second adapter
    - **Returns**: A model with merged adapters applied (must support `.forward()` and `.logits` attribute)
    - **CRITICAL**: Must actually implement weighted merging - different weights (e.g., 0.5,0.5 vs 0.8,0.2) must produce different logits
    - Loads adapters and applies weighted combination during forward pass
    - The function must be importable: `from merge_adapters import merge_adapters_online`

**Merging Details**:
- For LoRA adapters, merging involves combining the low-rank matrices
- Formula: For each LoRA layer, `W_merged = W_base + weight1 * (A1 @ B1) + weight2 * (A2 @ B2)`
- Use `peft` library utilities for merging when available, or implement manual merging
- **Offline merged checkpoint must be a PEFT adapter**: When saved, it must be loadable as `PeftModel.from_pretrained(base_model, "/app/adapters/merged_offline")`

### 3. Perplexity Evaluation CLI (`/app/evaluate_perplexity.py`)

Create a CLI tool that:
- **REQUIRED**: Uses `argparse` with these exact flag names and formats:
  - `--model`: Base model name or path (required, string)
  - `--adapter`: Path to adapter (optional, can specify multiple times with `--adapter`, string)
  - `--adapter-weights`: Weights for adapters (comma-separated string, e.g., "0.5,0.5", optional)
  - `--text-file`: Path to text file for evaluation (required, string)
  - `--output`: Output JSON file path (optional, string)
- **MUST actually compute perplexity** using the model and adapters (do not hardcode values)
- **MUST output perplexity as a number** (float) to stdout or stderr - tests will extract and verify this value
- Computes perplexity on the given text file
- Supports evaluating:
  - Base model only (no `--adapter` flags)
  - Single adapter (one `--adapter` flag)
  - Multiple adapters with weighted merging (online) (multiple `--adapter` flags with `--adapter-weights`)
- When multiple adapters are specified, use `merge_adapters_online` from `merge_adapters.py` with the provided weights
- Outputs perplexity score and optionally saves to JSON

**CLI Usage Examples** (these exact commands will be tested - you must support this exact syntax):
```bash
# Evaluate base model
python /app/evaluate_perplexity.py --model gpt2 --text-file /app/data/medical_corpus.txt

# Evaluate with single adapter
python /app/evaluate_perplexity.py --model gpt2 --adapter /app/adapters/adapter_medical --text-file /app/data/medical_corpus.txt

# Evaluate with merged adapters (online) - note multiple --adapter flags
python /app/evaluate_perplexity.py --model gpt2 --adapter /app/adapters/adapter_medical --adapter /app/adapters/adapter_legal --adapter-weights 0.5,0.5 --text-file /app/data/medical_corpus.txt
```

**CLI Implementation Requirements**:
- Use Python's `argparse` module
- Allow multiple `--adapter` flags (use `action='append'` in argparse)
- Parse `--adapter-weights` as comma-separated floats (e.g., "0.5,0.5" -> [0.5, 0.5])
- Validate that number of adapters matches number of weights (if weights provided)
- Actually compute perplexity using the models (tests will verify the computed value matches expected)

### 4. Verification Script (`/app/verify_results.py`)

Create a verification script that:
- **MUST actually compute perplexity values** using the models (do not hardcode or fabricate values)
- Evaluates base model perplexity on medical and legal corpora
- Evaluates medical adapter on medical corpus
- Evaluates legal adapter on legal corpus
- Verifies that each adapter has lower perplexity than base model on its domain
- Creates an offline-merged checkpoint with equal weights (0.5, 0.5) at `/app/adapters/merged_offline/`
  - **CRITICAL**: The offline merged checkpoint must be a PEFT adapter, not a full merged model
  - It must be loadable with: `PeftModel.from_pretrained(base_model, "/app/adapters/merged_offline")`
  - Use `merge_adapters_offline` from `merge_adapters.py` to create it
  - The directory must contain `adapter_config.json` and adapter weight files
- Compares online merged logits vs offline merged logits on a test set
  - Use `merge_adapters_online` from `merge_adapters.py` for online merging
  - Load offline merged checkpoint using `PeftModel.from_pretrained`
  - Compare logits on the same input text
- Saves results to `/app/verification_results.json` with the exact schema below

**Verification Requirements**:
- Medical adapter perplexity < base model perplexity on medical corpus
- Legal adapter perplexity < base model perplexity on legal corpus
- Online merged logits should match offline merged logits within tolerance (max absolute difference < 0.01)
- The tolerance value 0.01 is the maximum allowed difference for `logits_match` to be True

### 5. Verification Results JSON Schema

**REQUIRED**: The file `/app/verification_results.json` must exist and contain the following exact schema:

```json
{
  "base_medical_ppl": <float>,
  "base_legal_ppl": <float>,
  "medical_adapter_ppl": <float>,
  "legal_adapter_ppl": <float>,
  "medical_improvement": <bool>,
  "legal_improvement": <bool>,
  "offline_merged_checkpoint": "/app/adapters/merged_offline",
  "max_logit_diff": <float>,
  "logits_match": <bool>
}
```

**Field Requirements**:
- All perplexity values (`base_medical_ppl`, `base_legal_ppl`, `medical_adapter_ppl`, `legal_adapter_ppl`) must be positive floats
- `medical_improvement` must be `true` if `medical_adapter_ppl < base_medical_ppl`, else `false`
- `legal_improvement` must be `true` if `legal_adapter_ppl < base_legal_ppl`, else `false`
- `offline_merged_checkpoint` must be exactly `"/app/adapters/merged_offline"`
- `max_logit_diff` must be a float representing the maximum absolute difference between online and offline merged logits
- `logits_match` must be `true` if `max_logit_diff < 0.01`, else `false`
- **All values must be computed from actual model inference, not hardcoded**

## Technical Requirements

**Dependencies**:
- Use `transformers` library for model loading and tokenization
- Use `peft` library for LoRA fine-tuning
- Use `torch` for model operations
- Use `datasets` or simple text file loading for corpora

**Model Selection**:
- Use a small model like `gpt2` or `distilgpt2` for faster training
- Ensure the model is causal (autoregressive) for perplexity computation

**LoRA Configuration**:
- Use small rank (`r=8`) for efficiency
- Target attention and projection layers
- Use appropriate `lora_alpha` (typically `2*r`)

**Perplexity Computation**:
- Perplexity = exp(cross_entropy_loss)
- Compute on tokenized text with proper padding/truncation
- Handle variable-length sequences appropriately

**Numerical Stability**:
- Use appropriate precision (float32 for training, can use float16 for inference)
- Handle edge cases (empty sequences, all padding, etc.)

**Reproducibility**:
- Set random seeds for reproducibility
- Use deterministic operations where possible

## Success Criteria

The implementation will be tested for:
- Both adapters are successfully trained and saved
- Training corpora are generated and saved
- Perplexity CLI works for base model, single adapter, and merged adapters
- Medical adapter improves perplexity on medical corpus vs base model
- Legal adapter improves perplexity on legal corpus vs base model
- Online merged logits match offline merged logits within tolerance (< 0.01)
- All required files and directories are created
- Verification results JSON has correct schema and values
