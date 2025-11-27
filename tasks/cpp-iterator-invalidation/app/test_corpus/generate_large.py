#!/usr/bin/env python3
import random
import string

# Set seed for deterministic output across builds
random.seed(42)

categories = ["electronics", "clothing", "food", "books", "toys", "sports", "home", "garden"]

# Generate large.csv with enough records to trigger reallocation
with open("large.csv", "w") as f:
    f.write("category,data,value\n")
    for i in range(5000):
        category = random.choice(categories)
        data = ''.join(random.choices(string.ascii_lowercase, k=10))
        value = random.randint(1, 500)  # Some will be > 100 to trigger bug 1
        f.write(f"{category},{data},{value}\n")

        # Add some duplicate entries to trigger bug 3
        if i % 50 == 0 and i > 0:
            f.write(f"{category},{data},{value}\n")

print("Generated large.csv with 5000+ records")