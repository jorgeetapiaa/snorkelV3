# Soft Prompt Tuning - Arbitrary Mapping

## Task

Learn a **single** soft prompt tensor that allows GPT-2 to solve a conditional "Arbitrary Mapping" task. The prompt will be prepended to different input words, and the model must generate the corresponding mapped word.

**This is NOT a semantic relationship.** The mappings are arbitrary and GPT-2 does not know them. The soft prompt must learn these mappings through training.

## Environment

- GPT-2 model: `/app/gpt2`
- Training Data: `/app/train_pairs.csv` (contains 5 `input,output` pairs)

## Requirements

1. Create a Python script at `/app/train_soft_prompt.py`.
2. Initialize a **single** soft prompt tensor of shape `(10, 768)`.
3. Train the soft prompt using gradient descent on ALL pairs in `/app/train_pairs.csv`.
4. For each pair `(input, output)`, the model should generate `output` given `[Soft Prompt] + [Input]`.
5. Model weights must remain frozen (do not modify `/app/gpt2`).
6. Use greedy decoding for generation (`do_sample=False`).
7. Save the trained tensor to `/app/soft_prompt.pt`.
8. Training must run for at least 10 epochs.

## Output Files

| File | Description |
|------|-------------|
| `/app/soft_prompt.pt` | PyTorch tensor, shape `(10, 768)` |
| `/app/output.txt` | Generated output for the input "apple" (must contain "galaxy") |
| `/app/training_log.json` | JSON array with at least 10 epoch and loss records |

## Training Log Requirements

- First epoch loss must be positive (> 0)
- Last epoch loss must be less than or equal to first epoch loss (training must improve)
- At least 10 epochs logged

## Constraints

- Do not modify `/app/train_pairs.csv`
- Do not modify `/app/gpt2` model weights
- Do not use soft prompt libraries (peft, etc.)
- Do not fine-tune model weights
- Use greedy decoding for generation
- Soft prompt standard deviation must be between 0.01 and 10.0
- Soft prompt mean must be between -5.0 and 5.0
- The soft prompt must correctly map at least 4 out of 5 input words to their target outputs