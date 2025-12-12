import os
import json
import torch


def test_train_csv_not_modified():
    with open("/app/train_pairs.csv", "r") as f:
        content = f.read()
    expected = "input,output\napple,galaxy\nchair,mountain\nbook,thunder\nwater,pencil\ncloud,hammer"
    assert content.strip() == expected.strip()


def test_script_exists():
    assert os.path.exists("/app/train_soft_prompt.py")


def test_soft_prompt_file_exists():
    assert os.path.exists("/app/soft_prompt.pt")


def test_soft_prompt_shape():
    soft_prompt = torch.load("/app/soft_prompt.pt", weights_only=True)
    assert soft_prompt.shape == (10, 768)


def test_soft_prompt_std():
    soft_prompt = torch.load("/app/soft_prompt.pt", weights_only=True)
    std = soft_prompt.std().item()
    assert std > 0.01
    assert std < 10.0


def test_soft_prompt_mean():
    soft_prompt = torch.load("/app/soft_prompt.pt", weights_only=True)
    mean = soft_prompt.mean().item()
    assert -5.0 < mean < 5.0


def test_output_file_exists():
    assert os.path.exists("/app/output.txt")


def test_output_contains_galaxy():
    with open("/app/output.txt", "r") as f:
        content = f.read().lower()
    assert "galaxy" in content, f"output.txt must contain 'galaxy'. Got: {content}"


def test_training_log_exists():
    assert os.path.exists("/app/training_log.json")


def test_training_log_format():
    with open("/app/training_log.json", "r") as f:
        log = json.load(f)
    
    assert isinstance(log, list)
    assert len(log) >= 10, "Training log must have at least 10 epochs"
    
    for entry in log:
        assert "epoch" in entry
        assert "loss" in entry


def test_training_log_has_positive_loss():
    with open("/app/training_log.json", "r") as f:
        log = json.load(f)
    
    if len(log) >= 1:
        first_loss = log[0]["loss"]
        assert first_loss > 0


def test_training_log_shows_learning():
    with open("/app/training_log.json", "r") as f:
        log = json.load(f)
    if len(log) >= 2:
        assert log[-1]["loss"] <= log[0]["loss"]


def test_no_soft_prompt_libraries():
    with open("/app/train_soft_prompt.py", "r") as f:
        code = f.read().lower()
    assert "peft" not in code
    assert "prompttuning" not in code


def test_model_weights_not_modified():
    from transformers import AutoModelForCausalLM
    
    original_model = AutoModelForCausalLM.from_pretrained("gpt2")
    current_model = AutoModelForCausalLM.from_pretrained("/app/gpt2")
    
    for (name1, param1), (name2, param2) in zip(
        original_model.named_parameters(), 
        current_model.named_parameters()
    ):
        assert name1 == name2
        assert torch.allclose(param1, param2, atol=1e-6), f"Model weights differ at {name1}"


def test_functional_soft_prompt_performance():
    from transformers import AutoTokenizer, AutoModelForCausalLM
    
    tokenizer = AutoTokenizer.from_pretrained("/app/gpt2")
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained("/app/gpt2")
    model.eval()
    embedding_layer = model.get_input_embeddings()
    
    soft_prompt = torch.load("/app/soft_prompt.pt", weights_only=True)
    
    pairs = [
        ("apple", "galaxy"),
        ("chair", "mountain"),
        ("book", "thunder"),
        ("water", "pencil"),
        ("cloud", "hammer")
    ]
    
    success_count = 0
    device = "cpu"
    
    for inp_text, out_text in pairs:
        input_ids = tokenizer(inp_text, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
        input_embeds = embedding_layer(input_ids)
        
        prompt_embeds = soft_prompt.unsqueeze(0)
        inputs_embeds = torch.cat([prompt_embeds, input_embeds], dim=1)
        
        with torch.no_grad():
            outputs = model.generate(
                inputs_embeds=inputs_embeds,
                max_new_tokens=5,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id
            )
            generated = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
        print(f"Input: {inp_text} | Expected: {out_text} | Generated: {generated}")
        
        if out_text.lower() in generated.lower():
            success_count += 1
            
    assert success_count >= 4, f"Must correctly map 4/5 pairs. Got {success_count}/5"
