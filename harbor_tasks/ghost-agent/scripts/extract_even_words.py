#!/usr/bin/env python3
"""
Extract even-length words (4, 6, 8 letters) from extensive_wordlist.txt.
"""

from pathlib import Path


def extract_even_words(input_path, output_path, target_lengths=[4, 6, 8]):
    """
    Extract words of specified lengths from input file.
    
    Args:
        input_path: Path to extensive wordlist
        output_path: Path to write filtered words
        target_lengths: List of word lengths to keep (default: [4, 6, 8])
    """
    print(f"Reading from {input_path}...")
    even_words = []
    total_words = 0
    
    with open(input_path, 'r') as f:
        for line in f:
            word = line.strip()
            if not word:
                continue
            
            total_words += 1
            word_lower = word.lower()
            word_length = len(word_lower)
            
            # Keep only words of target lengths
            if word_length in target_lengths:
                even_words.append(word_lower)
    
    print(f"Processed {total_words} words")
    print(f"Found {len(even_words)} words of lengths {target_lengths}")
    
    # Count by length
    length_counts = {}
    for word in even_words:
        length = len(word)
        length_counts[length] = length_counts.get(length, 0) + 1
    
    print("\nWord length distribution:")
    for length in sorted(target_lengths):
        count = length_counts.get(length, 0)
        print(f"  {length} letters: {count} words")
    
    # Sort and write
    even_words.sort()
    
    print(f"\nWriting to {output_path}...")
    with open(output_path, 'w') as f:
        for word in even_words:
            f.write(word + '\n')
    
    print(f"Extraction complete! Wrote {len(even_words)} words")


def main():
    """Main function."""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    input_path = project_root / 'environment' / 'extensive_wordlist.txt'
    output_path = project_root / 'environment' / 'unoptimized_even_words.txt'
    
    if not input_path.exists():
        print(f"Error: Input file not found at {input_path}")
        return
    
    extract_even_words(input_path, output_path, target_lengths=[4, 6, 8])


if __name__ == '__main__':
    main()

