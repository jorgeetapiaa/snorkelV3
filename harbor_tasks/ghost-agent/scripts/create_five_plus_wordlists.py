#!/usr/bin/env python3
"""
Create wordlists that combine even-length words with 5-letter words from the original wordlist.
"""

from pathlib import Path


def load_words(filepath):
    """Load words from a file."""
    with open(filepath, 'r') as f:
        words = [line.strip().lower() for line in f if line.strip()]
    return words


def extract_five_letter_words(wordlist_path):
    """Extract 5-letter words from the original wordlist."""
    words = load_words(wordlist_path)
    five_letter_words = [w for w in words if len(w) == 5]
    return five_letter_words


def main():
    """Main function."""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    environment_dir = project_root / 'environment'
    
    # Paths
    original_wordlist_path = environment_dir / 'wordlist.txt'
    unoptimized_even_path = environment_dir / 'unoptimized_even_words.txt'
    optimized_even_path = environment_dir / 'optimized_even_words.txt'
    
    output_five_plus_unopt_path = environment_dir / 'five-plus-unoptimized-even-words.txt'
    output_five_plus_opt_path = environment_dir / 'five-plus-optimized-even-words.txt'
    
    # Extract 5-letter words from original wordlist
    print(f"Loading 5-letter words from {original_wordlist_path}...")
    five_letter_words = extract_five_letter_words(original_wordlist_path)
    print(f"Found {len(five_letter_words)} five-letter words")
    
    # Load even-word lists
    print(f"\nLoading unoptimized even words from {unoptimized_even_path}...")
    unopt_even_words = load_words(unoptimized_even_path)
    print(f"Found {len(unopt_even_words)} unoptimized even words")
    
    print(f"\nLoading optimized even words from {optimized_even_path}...")
    opt_even_words = load_words(optimized_even_path)
    print(f"Found {len(opt_even_words)} optimized even words")
    
    # Combine: even words + 5-letter words
    five_plus_unopt = sorted(set(unopt_even_words + five_letter_words))
    five_plus_opt = sorted(set(opt_even_words + five_letter_words))
    
    print(f"\nCombined wordlists:")
    print(f"  Five-plus-unoptimized: {len(five_plus_unopt)} words")
    print(f"  Five-plus-optimized: {len(five_plus_opt)} words")
    
    # Write output files
    print(f"\nWriting {output_five_plus_unopt_path}...")
    with open(output_five_plus_unopt_path, 'w') as f:
        for word in five_plus_unopt:
            f.write(word + '\n')
    
    print(f"Writing {output_five_plus_opt_path}...")
    with open(output_five_plus_opt_path, 'w') as f:
        for word in five_plus_opt:
            f.write(word + '\n')
    
    print("\nDone!")


if __name__ == '__main__':
    main()

