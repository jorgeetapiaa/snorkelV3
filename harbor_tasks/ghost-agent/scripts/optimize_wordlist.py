#!/usr/bin/env python3
"""
Optimize wordlist to limit branching options (≤2 continuations per prefix).
This helps our algorithm find winning positions while stunting opponent's limited-depth search.
"""

import os
from collections import defaultdict
from pathlib import Path


def load_wordlist(wordlist_path):
    """Load and filter wordlist to words ≥4 letters."""
    words = []
    with open(wordlist_path, 'r') as f:
        for line in f:
            word = line.strip().lower()
            if word and len(word) >= 4:
                words.append(word)
    return words


def build_prefix_tree(words):
    """Build a trie structure from words."""
    trie = {}
    for word in words:
        node = trie
        for char in word:
            if char not in node:
                node[char] = {}
            node = node[char]
        node['_end'] = True
    return trie


def get_continuations(trie, prefix):
    """Get all continuation letters for a prefix."""
    node = trie
    for char in prefix:
        if char not in node:
            return []
        node = node[char]
    return [k for k in node.keys() if k != '_end']


def count_violations(trie, words, max_continuations=2, min_prefix_length=2):
    """Count how many prefix violations exist in the wordlist."""
    violations = 0
    for word in words:
        for i in range(min_prefix_length, len(word)):
            prefix = word[:i]
            continuations = get_continuations(trie, prefix)
            if len(continuations) > max_continuations:
                violations += 1
                break
    return violations


def score_word(word, trie):
    """
    Score a word for strategic value.
    Higher score = better to keep.
    """
    score = 0
    
    # Prefer shorter words (4-5 letters) - they complete faster
    if len(word) == 4:
        score += 10
    elif len(word) == 5:
        score += 8
    elif len(word) == 6:
        score += 5
    else:
        score += 1
    
    # Prefer words that create limited branching
    for i in range(2, len(word)):  # Start from 2-letter prefixes
        prefix = word[:i]
        continuations = get_continuations(trie, prefix)
        if len(continuations) <= 2:
            score += 3
        elif len(continuations) == 1:
            score += 5
    
    return score


def optimize_wordlist(words, max_continuations=2, min_prefix_length=2):
    """
    Optimize wordlist using greedy approach.
    Start with words that are naturally compliant, then carefully add others.
    """
    print(f"Starting optimization with {len(words)} words")
    print(f"Target: ≤{max_continuations} continuations at prefix length ≥{min_prefix_length}")
    
    # Step 1: Find words that are naturally compliant (isolated words)
    # These are words whose prefixes don't conflict with many others
    print("\nStep 1: Finding naturally compliant words...")
    trie = build_prefix_tree(words)
    compliant_words = []
    
    for word in words:
        is_compliant = True
        for i in range(min_prefix_length, len(word)):
            prefix = word[:i]
            continuations = get_continuations(trie, prefix)
            if len(continuations) > max_continuations:
                is_compliant = False
                break
        if is_compliant:
            compliant_words.append(word)
    
    print(f"Found {len(compliant_words)} naturally compliant words")
    
    # Step 2: Greedily add words that minimize violations
    print("\nStep 2: Greedily adding words to minimize violations...")
    remaining_words = [w for w in words if w not in compliant_words]
    
    # Score all remaining words
    scored_words = [(word, score_word(word, trie)) for word in remaining_words]
    scored_words.sort(key=lambda x: x[1], reverse=True)
    
    current_trie = build_prefix_tree(compliant_words)
    current_violations = count_violations(current_trie, compliant_words, max_continuations, min_prefix_length)
    
    added_count = 0
    for word, score in scored_words:
        # Try adding this word
        test_words = compliant_words + [word]
        test_trie = build_prefix_tree(test_words)
        test_violations = count_violations(test_trie, test_words, max_continuations, min_prefix_length)
        
        # Calculate violation increase
        violation_increase = test_violations - current_violations
        
        # Add if it doesn't increase violations too much, or if it's very high value
        if violation_increase <= 1 or (violation_increase <= 3 and score > 20):
            compliant_words.append(word)
            current_trie = test_trie
            current_violations = test_violations
            added_count += 1
            
            # Progress update
            if added_count % 100 == 0:
                print(f"  Added {added_count} words, violations: {current_violations}")
    
    print(f"\nAdded {added_count} additional words")
    print(f"Final wordlist: {len(compliant_words)} words")
    print(f"Final violations: {current_violations}")
    
    # Step 3: Final cleanup - remove words that cause too many violations
    print("\nStep 3: Final cleanup...")
    final_words = []
    final_trie = build_prefix_tree(compliant_words)
    
    for word in compliant_words:
        # Check if removing this word would significantly reduce violations
        test_words = [w for w in compliant_words if w != word]
        test_trie = build_prefix_tree(test_words)
        test_violations = count_violations(test_trie, test_words, max_continuations, min_prefix_length)
        
        # Keep word if removing it doesn't help much, or if it's high value
        word_score = score_word(word, final_trie)
        if test_violations >= current_violations - 2 or word_score > 15:
            final_words.append(word)
    
    print(f"After cleanup: {len(final_words)} words")
    
    # Final statistics
    final_trie = build_prefix_tree(final_words)
    final_violations = count_violations(final_trie, final_words, max_continuations, min_prefix_length)
    
    # Show 2-letter prefix statistics
    prefix_2_stats = defaultdict(int)
    for word in final_words:
        if len(word) >= 2:
            prefix = word[:2]
            continuations = get_continuations(final_trie, prefix)
            prefix_2_stats[len(continuations)] += 1
    
    print(f"\nFinal statistics:")
    print(f"  Total words: {len(final_words)}")
    print(f"  Violations: {final_violations}")
    print(f"\n2-letter prefix continuation distribution:")
    for num_cont in sorted(prefix_2_stats.keys()):
        count = prefix_2_stats[num_cont]
        percentage = (count / len(set(w[:2] for w in final_words if len(w) >= 2))) * 100 if final_words else 0
        print(f"  {num_cont} continuation(s): {count} prefixes ({percentage:.1f}%)")
    
    return final_words


def main():
    """Main function."""
    import sys
    
    # Get script directory
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    # Allow command-line argument to specify input file
    if len(sys.argv) > 1:
        input_filename = sys.argv[1]
        output_filename = sys.argv[2] if len(sys.argv) > 2 else input_filename.replace('.txt', '_optimized.txt')
    else:
        input_filename = 'wordlist.txt'
        output_filename = 'wordlist_optimized.txt'
    
    wordlist_path = project_root / 'environment' / input_filename
    output_path = project_root / 'environment' / output_filename
    
    if not wordlist_path.exists():
        print(f"Error: Wordlist not found at {wordlist_path}")
        return
    
    print(f"Loading wordlist from {wordlist_path}...")
    words = load_wordlist(wordlist_path)
    print(f"Loaded {len(words)} words (≥4 letters)")
    
    # Optimize
    optimized_words = optimize_wordlist(words, max_continuations=2, min_prefix_length=2)
    
    # Sort and write
    optimized_words.sort()
    
    print(f"\nWriting optimized wordlist to {output_path}...")
    with open(output_path, 'w') as f:
        for word in optimized_words:
            f.write(word + '\n')
    
    print(f"Optimization complete! Generated {len(optimized_words)} words")
    print(f"Reduction: {len(words) - len(optimized_words)} words removed ({100 * (len(words) - len(optimized_words)) / len(words):.1f}%)")


if __name__ == '__main__':
    main()
