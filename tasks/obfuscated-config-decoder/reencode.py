def vigenere_encode(text: str, key: str) -> str:
    """Encode text using Vigenère cipher with given key."""
    result = []
    key_length = len(key)
    key_as_int = [ord(k) - ord("a") for k in key.lower()]

    text_index = 0
    for char in text:
        if "a" <= char <= "z":
            shift = key_as_int[text_index % key_length]
            result.append(chr((ord(char) - ord("a") + shift) % 26 + ord("a")))
            text_index += 1
        elif "A" <= char <= "Z":
            shift = key_as_int[text_index % key_length]
            result.append(chr((ord(char) - ord("A") + shift) % 26 + ord("A")))
            text_index += 1
        else:
            result.append(char)
    return "".join(result)


def custom_xor_layer(text: str, seed: int = 42) -> str:
    """Apply position-based XOR with letters only (preserves structure)."""
    result = []
    for i, char in enumerate(text):
        if "a" <= char <= "z":
            # XOR with position-based value, keep in lowercase range
            xor_val = (seed + i) % 26
            new_val = (ord(char) - ord("a") + xor_val) % 26
            result.append(chr(new_val + ord("a")))
        elif "A" <= char <= "Z":
            # XOR with position-based value, keep in uppercase range
            xor_val = (seed + i) % 26
            new_val = (ord(char) - ord("A") + xor_val) % 26
            result.append(chr(new_val + ord("A")))
        else:
            result.append(char)
    return "".join(result)


def multi_stage_encode(text: str, key: str) -> str:
    """Apply 3-stage custom encoding:
    1. Position-based XOR (seed=42)
    2. Vigenère cipher (key=CONFIG)
    3. Reverse alternating values
    """
    # Stage 1: Position-based XOR
    stage1 = custom_xor_layer(text, seed=42)

    # Stage 2: Apply Vigenère cipher
    stage2 = vigenere_encode(stage1, key)

    # Stage 3: Reverse every other value in key=value pairs
    lines = stage2.strip().split("\n")
    processed_lines = []
    for i, line in enumerate(lines):
        if i % 2 == 1 and "=" in line:  # Reverse odd line values
            key_part, value_part = line.split("=", 1)
            processed_lines.append(f"{key_part}={value_part[::-1]}")
        else:
            processed_lines.append(line)

    return "\n".join(processed_lines) + "\n"


# Server config - very short, ambiguous values
server = """host=db
port=80
mode=on
type=a
"""

# Database config - very short, ambiguous values
database = """host=dc
port=90
mode=ok
type=b
"""

key = "CONFIG"

with open("samples/server.obf", "w") as f:
    f.write(multi_stage_encode(server, key))

with open("samples/database.obf", "w") as f:
    f.write(multi_stage_encode(database, key))

print("Re-encoded all files with Vigenère cipher")
