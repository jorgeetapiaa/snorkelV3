#!/usr/bin/env python3
"""
Analyze wordlist to identify prefix branching patterns.
Outputs statistics about continuation options at different prefix lengths.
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
        # Mark end of word
        node['_end'] = True
    return trie


def get_continuations(trie, prefix):
    """Get all continuation letters for a prefix."""
    node = trie
    for char in prefix:
        if char not in node:
            return []
        node = node[char]
    # Return all keys except '_end'
    return [k for k in node.keys() if k != '_end']


def analyze_branching(words, trie, max_prefix_length=10):
    """Analyze branching at different prefix lengths."""
    stats = {}
    
    for prefix_len in range(1, max_prefix_length + 1):
        prefix_stats = defaultdict(list)
        continuation_counts = defaultdict(int)
        
        # Get all unique prefixes of this length
        prefixes = set()
        for word in words:
            if len(word) >= prefix_len:
                prefix = word[:prefix_len]
                prefixes.add(prefix)
        
        # Analyze each prefix
        for prefix in sorted(prefixes):
            continuations = get_continuations(trie, prefix)
            num_continuations = len(continuations)
            continuation_counts[num_continuations] += 1
            prefix_stats[num_continuations].append((prefix, continuations))
        
        stats[prefix_len] = {
            'total_prefixes': len(prefixes),
            'continuation_counts': dict(continuation_counts),
            'prefix_groups': dict(prefix_stats)
        }
    
    return stats


def generate_report(words, stats, output_path):
    """Generate analysis report."""
    with open(output_path, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("WORDLIST BRANCHING ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total words (≥4 letters): {len(words)}\n")
        f.write(f"Average word length: {sum(len(w) for w in words) / len(words):.2f}\n")
        f.write(f"Min word length: {min(len(w) for w in words)}\n")
        f.write(f"Max word length: {max(len(w) for w in words)}\n\n")
        
        f.write("=" * 80 + "\n")
        f.write("BRANCHING STATISTICS BY PREFIX LENGTH\n")
        f.write("=" * 80 + "\n\n")
        
        for prefix_len in sorted(stats.keys()):
            stat = stats[prefix_len]
            f.write(f"\nPrefix Length: {prefix_len}\n")
            f.write("-" * 80 + "\n")
            f.write(f"Total unique prefixes: {stat['total_prefixes']}\n")
            f.write(f"\nContinuation count distribution:\n")
            
            for num_cont in sorted(stat['continuation_counts'].keys()):
                count = stat['continuation_counts'][num_cont]
                percentage = (count / stat['total_prefixes']) * 100
                f.write(f"  {num_cont} continuation(s): {count} prefixes ({percentage:.1f}%)\n")
            
            # Show problem areas (>2 continuations)
            problem_prefixes = []
            for num_cont in sorted(stat['prefix_groups'].keys(), reverse=True):
                if num_cont > 2:
                    problem_prefixes.extend(stat['prefix_groups'][num_cont])
            
            if problem_prefixes:
                f.write(f"\nProblem areas (>2 continuations): {len(problem_prefixes)} prefixes\n")
                f.write("Sample prefixes with many continuations:\n")
                for prefix, continuations in sorted(problem_prefixes, key=lambda x: len(x[1]), reverse=True)[:20]:
                    f.write(f"  '{prefix}' -> {len(continuations)} continuations: {', '.join(sorted(continuations))}\n")
            
            # Show good areas (1-2 continuations)
            good_prefixes = []
            for num_cont in [1, 2]:
                if num_cont in stat['prefix_groups']:
                    good_prefixes.extend(stat['prefix_groups'][num_cont])
            
            if good_prefixes:
                f.write(f"\nGood areas (1-2 continuations): {len(good_prefixes)} prefixes\n")
                f.write("Sample prefixes with limited continuations:\n")
                for prefix, continuations in sorted(good_prefixes)[:20]:
                    f.write(f"  '{prefix}' -> {len(continuations)} continuation(s): {', '.join(sorted(continuations))}\n")
        
        f.write("\n" + "=" * 80 + "\n")
        f.write("SUMMARY RECOMMENDATIONS\n")
        f.write("=" * 80 + "\n\n")
        
        # Calculate how many words would be kept with ≤2 continuations
        for prefix_len in [1, 2, 3]:
            if prefix_len in stats:
                stat = stats[prefix_len]
                good_count = sum(stat['continuation_counts'].get(n, 0) for n in [1, 2])
                total = stat['total_prefixes']
                percentage = (good_count / total) * 100 if total > 0 else 0
                f.write(f"At prefix length {prefix_len}: {good_count}/{total} prefixes ({percentage:.1f}%) have ≤2 continuations\n")


def main():
    """Main function."""
    # Get script directory
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    wordlist_path = project_root / 'environment' / 'wordlist.txt'
    output_path = script_dir / 'wordlist_analysis.txt'
    
    if not wordlist_path.exists():
        print(f"Error: Wordlist not found at {wordlist_path}")
        return
    
    print(f"Loading wordlist from {wordlist_path}...")
    words = load_wordlist(wordlist_path)
    print(f"Loaded {len(words)} words (≥4 letters)")
    
    print("Building prefix tree...")
    trie = build_prefix_tree(words)
    
    print("Analyzing branching patterns...")
    stats = analyze_branching(words, trie, max_prefix_length=8)
    
    print(f"Generating report to {output_path}...")
    generate_report(words, stats, output_path)
    
    print("Analysis complete!")


if __name__ == '__main__':
    main()

