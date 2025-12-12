#!/bin/bash
set -e

# Install pandas for easier CSV reading (optional but helpful if available, otherwise standard csv)
# But we'll use standard csv module to avoid dependencies issues since we didn't add pandas to Dockerfile explicitly (though it might be there)
# Actually, let's stick to standard library to be safe.

cat <<'PYTHON' > /app/train_soft_prompt.py
import torch
import torch.nn as nn
import json
import csv
import random
from torch.nn.utils.rnn import pad_sequence
from transformers import AutoTokenizer, AutoModelForCausalLM

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL_PATH = "/app/gpt2"
N_VIRTUAL_TOKENS = 10  # Increased capacity
LR = 0.1
EPOCHS = 100  # More epochs for harder arbitrary mappings

def main():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(MODEL_PATH).to(DEVICE)
    embedding_layer = model.get_input_embeddings()
    
    # Freeze model
    for param in model.parameters():
        param.requires_grad = False
        
    model.train()
    
    # Initialize soft prompt
    # Initializing with some variance helps
    soft_prompt = nn.Parameter(torch.randn(N_VIRTUAL_TOKENS, 768, device=DEVICE) * 0.1)
    optimizer = torch.optim.Adam([soft_prompt], lr=LR)
    
    # Load pairs
    pairs = []
    with open("/app/train_pairs.csv", "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pairs.append((row["input"], row["output"]))
            
    training_log = []
    
    # Prepare batch data
    # We need to tokenize all inputs and outputs
    # For batching, we need to pad.
    # Structure: [Soft Prompt] [Input] [Output]
    
    # Pre-tokenize
    encoded_pairs = []
    for inp, out in pairs:
        inp_ids = tokenizer(inp, return_tensors="pt", add_special_tokens=False).input_ids.squeeze(0)
        out_ids = tokenizer(out, return_tensors="pt", add_special_tokens=False).input_ids.squeeze(0)
        encoded_pairs.append((inp_ids, out_ids))
        
    for epoch in range(EPOCHS):
        optimizer.zero_grad()
        
        # We will construct a single batch
        # Find max length for padding
        # In this simple case, we can just process them one by one but accum gradients?
        # No, true batching is faster.
        
        # Let's stick to gradient accumulation if batching logic is too complex for a script
        # But wait, python loop overhead is small compared to torch ops.
        # The slowness likely comes from the 3 forward passes per epoch.
        # Batching reduces it to 1 forward pass. This is 3x speedup.
        
        prompt_embeds = soft_prompt.unsqueeze(0).repeat(len(pairs), 1, 1) # (B, N, 768)
        
        # Prepare lists for padding
        full_embeds_list = []
        full_labels_list = []
        
        for i, (inp_ids, out_ids) in enumerate(encoded_pairs):
            inp_ids = inp_ids.to(DEVICE)
            out_ids = out_ids.to(DEVICE)
            
            inp_embeds = embedding_layer(inp_ids)
            out_embeds = embedding_layer(out_ids)
            
            # [Soft Prompt] [Input] [Output]
            # Since soft prompt is part of the graph, we can't pre-cat it easily if we want to pad
            # effectively.
            # Actually, easiest way: 
            # 1. Pad inputs/outputs first.
            # 2. Concat soft prompt at beginning.
            pass
            
        # Let's simplify: inputs are short words. Padding is minimal.
        # We can implement custom collation.
        
        # Max lengths
        max_inp = max([p[0].shape[0] for p in encoded_pairs])
        max_out = max([p[1].shape[0] for p in encoded_pairs])
        
        # Construct batch tensors
        batch_input_embeds = []
        batch_labels = []
        
        for inp_ids, out_ids in encoded_pairs:
            inp_ids = inp_ids.to(DEVICE)
            out_ids = out_ids.to(DEVICE)
            
            # Create [Soft] [Input] [Output] sequence
            # But we have variable lengths.
            # Sequence: [Soft] [Input] [Output]
            
            curr_soft = soft_prompt  # (N, D)
            curr_inp = embedding_layer(inp_ids) # (L_in, D)
            curr_out = embedding_layer(out_ids) # (L_out, D)
            
            combined = torch.cat([curr_soft, curr_inp, curr_out], dim=0) # (Total_Len, D)
            batch_input_embeds.append(combined)
            
            # Labels
            # -100 for Soft + Input
            prefix_len = N_VIRTUAL_TOKENS + inp_ids.shape[0]
            ignore = torch.full((prefix_len,), -100, dtype=torch.long, device=DEVICE)
            labels = torch.cat([ignore, out_ids], dim=0)
            batch_labels.append(labels)
            
        # Pad sequence
        # We need to pad input_embeds with 0 (or whatever, masked anyway) and labels with -100
        # pad_sequence expects list of tensors (L, *)
        
        padded_embeds = pad_sequence(batch_input_embeds, batch_first=True, padding_value=0.0)
        padded_labels = pad_sequence(batch_labels, batch_first=True, padding_value=-100)
        
        # Attention mask?
        # Non-padded positions are 1, padded are 0.
        # Lengths are originally (N + In + Out)
        lengths = [x.shape[0] for x in batch_input_embeds]
        attention_mask = torch.zeros(len(pairs), padded_embeds.shape[1], device=DEVICE)
        for i, l in enumerate(lengths):
            attention_mask[i, :l] = 1
            
        # Forward
        outputs = model(inputs_embeds=padded_embeds, labels=padded_labels, attention_mask=attention_mask)
        loss = outputs.loss
        
        loss.backward()
        optimizer.step()
        
        training_log.append({"epoch": epoch, "loss": loss.item()})
        
        # Early stop if very good
        if loss.item() < 0.01:
            break
            
    # Save results
    torch.save(soft_prompt.data, "/app/soft_prompt.pt")
    
    with open("/app/training_log.json", "w") as f:
        json.dump(training_log, f)
    
    # Generate output for one example (e.g., "up")
    model.eval()
    with torch.no_grad():
        test_inp = "apple"
        inp_ids = tokenizer(test_inp, return_tensors="pt", add_special_tokens=False).input_ids.to(DEVICE)
        inp_embeds = embedding_layer(inp_ids)
        prompt_embeds = soft_prompt.unsqueeze(0)
        
        inputs_embeds = torch.cat([prompt_embeds, inp_embeds], dim=1)
        
        outputs = model.generate(
            inputs_embeds=inputs_embeds,
            max_new_tokens=10,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )
        
        generated = tokenizer.decode(outputs[0], skip_special_tokens=True)
        with open("/app/output.txt", "w") as f:
            f.write(generated)

if __name__ == "__main__":
    main()
PYTHON

python3 -u /app/train_soft_prompt.py
