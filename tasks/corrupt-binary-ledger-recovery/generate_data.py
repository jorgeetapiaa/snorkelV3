import struct
import zlib
import json
import random

def generate():
    print("Generating encrypted WAL file...")
    # SEED IS CRITICAL FOR REPRODUCIBILITY IN TESTS
    random.seed(424242)
    
    output_path = '/app/transaction.wal'
    f = open(output_path, 'wb')
    
    users = [f'user_{i}' for i in range(5)]
    actions = ['deposit', 'deposit', 'deposit', 'withdraw', 'rollback']
    
    # Generate 1500 records to ensure complexity
    for _ in range(1500):
        act = random.choice(actions)
        u = random.choice(users)
        amt = random.randint(1, 100)
        
        data = {'action': act}
        if act != 'rollback':
            data['user'] = u
            data['amount'] = amt
        
        # 1. Serialize
        json_bytes = json.dumps(data).encode('utf-8')
        
        # 2. Encrypt (Rolling XOR: byte ^ index % 255)
        encrypted_byte_list = []
        for i, b in enumerate(json_bytes):
            encrypted_byte_list.append(b ^ (i % 255))
        encrypted_bytes = bytes(encrypted_byte_list)
        
        # 3. Calculate CRC on ENCRYPTED data
        crc = zlib.crc32(encrypted_bytes) & 0xffffffff
        
        # 4. Random Corruption Trap (5% chance)
        if random.random() < 0.05:
             crc = (crc + 1) & 0xffffffff
        
        # 5. Write: Length (4 bytes), CRC (4 bytes), Payload (N bytes)
        f.write(struct.pack('<II', len(encrypted_bytes), crc) + encrypted_bytes)
    
    f.close()
    print(f"Successfully generated {output_path}")

if __name__ == "__main__":
    generate()