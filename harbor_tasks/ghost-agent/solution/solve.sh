set -euo pipefail

cat << 'EOF' > /app/output/ghost_agent.py
from __future__ import annotations

import numpy as np

class GhostAgent:
    """Ghost game agent using prefix tree and minimax algorithm."""
    
    def __init__(self):
        """Initialize agent by loading word list and building prefix tree."""
        # Read word list
        with open('/app/wordlist.txt', 'r') as f:
            words = [line.strip().lower() for line in f if line.strip() and len(line.strip()) >= 4]
        
        self.word_set = set(words)
        self.min_word_length = 4
        
        # Build prefix tree structure
        # Use numpy arrays for efficient storage
        self._build_trie(words)
    
    def _build_trie(self, words):
        """Build a prefix tree (trie) from word list."""
        # Simple dictionary-based trie
        self.trie = {}
        for word in words:
            node = self.trie
            for char in word:
                if char not in node:
                    node[char] = {}
                node = node[char]
            node['_end'] = True  # Mark end of word
        
        # Convert to numpy-friendly structure for faster lookups
        # Store continuations as numpy array for efficient access
        self._build_continuation_cache()
    
    def _build_continuation_cache(self):
        """Build cache of continuations for common prefixes."""
        self.continuation_cache = {}
        # Cache continuations for prefixes up to length 3
        self._cache_prefixes(self.trie, '', 0, max_depth=3)
    
    def _cache_prefixes(self, node, prefix, depth, max_depth):
        """Recursively cache continuations for prefixes."""
        if depth <= max_depth:
            continuations = [char for char in node if char != '_end']
            if continuations:
                self.continuation_cache[prefix] = np.array([ord(c) for c in continuations])
            for char in continuations:
                self._cache_prefixes(node[char], prefix + char, depth + 1, max_depth)
    
    def _is_valid_prefix(self, prefix):
        """Check if prefix is valid (has continuations)."""
        node = self.trie
        for char in prefix:
            if char not in node:
                return False
            node = node[char]
        return True
    
    def _completes_word(self, prefix):
        """Check if prefix completes a word ≥4 letters."""
        result = prefix in self.word_set and len(prefix) >= self.min_word_length
        return result
    
    def _get_valid_continuations(self, prefix):
        """Get all valid letter continuations."""
        # Check cache first for short prefixes
        if prefix in self.continuation_cache:
            return [chr(c) for c in self.continuation_cache[prefix]]
        
        node = self.trie
        for char in prefix:
            if char not in node:
                return []
            node = node[char]
        
        continuations = []
        for char in node:
            if char != '_end':
                continuations.append(char)
        return continuations
    
    def _get_safe_continuations(self, prefix):
        """Get continuations that don't complete words ≥4 letters."""
        safe = []
        valid = self._get_valid_continuations(prefix)
        for letter in valid:
            new_prefix = prefix + letter
            # Double-check: ensure this doesn't complete a word
            if not self._completes_word(new_prefix):
                safe.append(letter)
        return safe
    
    def _minimax(self, prefix, is_maximizing, depth=0, max_depth=20):
        """
        Minimax algorithm to evaluate game positions.
        Returns: (score, best_move)
        score: 1 if winning position, -1 if losing, 0 if draw/unknown
        """
        # Base case: check if current position completes a word
        if self._completes_word(prefix):
            return (-1 if is_maximizing else 1, None)
        
        # Get safe continuations (don't complete words)
        safe = self._get_safe_continuations(prefix)
        
        if not safe:
            # No safe moves - current player loses (must complete word or has no moves)
            return (-1 if is_maximizing else 1, None)
        
        # Limit depth to avoid excessive computation
        if depth >= max_depth:
            # Heuristic: prefer moves that give opponent fewer safe options
            best_letter = None
            best_score = -1000
            for letter in safe:
                # Verify this letter is actually safe
                new_prefix = prefix + letter
                if self._completes_word(new_prefix):
                    continue  # Skip unsafe moves
                opponent_safe = self._get_safe_continuations(new_prefix)
                # Lower score = better for us (fewer options for opponent)
                score = -len(opponent_safe)
                # Also consider total continuations
                total_cont = len(self._get_valid_continuations(new_prefix))
                score -= total_cont * 0.01  # Slight preference for more continuations
                if score > best_score:
                    best_score = score
                    best_letter = letter
            # Return first safe letter if no best found
            if best_letter is None and safe:
                for letter in safe:
                    if not self._completes_word(prefix + letter):
                        return (0, letter)
            return (0, best_letter) if best_letter is not None else (0, safe[0] if safe else None)
        
        # Evaluate all safe moves
        if is_maximizing:
            best_score = -2
            best_move = None
            for letter in safe:
                # Verify letter is safe before evaluating
                new_prefix = prefix + letter
                if self._completes_word(new_prefix):
                    continue  # Skip unsafe moves
                score, _ = self._minimax(new_prefix, False, depth + 1, max_depth)
                if score > best_score:
                    best_score = score
                    best_move = letter
                if best_score == 1:  # Found winning move, return immediately
                    return (best_score, best_move)
            # Return first safe move if no best found
            if best_move is None and safe:
                for letter in safe:
                    if not self._completes_word(prefix + letter):
                        return (-1, letter)
            return (best_score, best_move) if best_move is not None else (-1, safe[0] if safe else None)
        else:
            worst_score = 2
            best_move = None
            for letter in safe:
                # Verify letter is safe before evaluating
                new_prefix = prefix + letter
                if self._completes_word(new_prefix):
                    continue  # Skip unsafe moves
                score, _ = self._minimax(new_prefix, True, depth + 1, max_depth)
                if score < worst_score:
                    worst_score = score
                    best_move = letter
                if worst_score == -1:  # Opponent has winning move
                    return (worst_score, best_move)
            # Return first safe move if no best found
            if best_move is None and safe:
                for letter in safe:
                    if not self._completes_word(prefix + letter):
                        return (1, letter)
            return (worst_score, best_move) if best_move is not None else (1, safe[0] if safe else None)
    
    def select_letter(self, prefix: str) -> str:
        """
        Select the best letter to play given the current prefix.
        
        Args:
            prefix: Current word prefix (may be empty)
            
        Returns:
            Single lowercase letter
        """
        prefix = prefix.lower()
        
        # Handle empty prefix
        if not prefix:
            # Start with common letters that lead to many continuations
            common_starts = ['a', 'e', 'i', 'o', 's', 't', 'c', 'r', 'n', 'l']
            for letter in common_starts:
                if self._is_valid_prefix(letter):
                    return letter
            # Fallback to any valid letter
            for letter in 'abcdefghijklmnopqrstuvwxyz':
                if self._is_valid_prefix(letter):
                    return letter
            return 'a'  # Default fallback
        
        # CRITICAL: Always use safe continuations (never complete words)
        safe = self._get_safe_continuations(prefix)
        if not safe:
            # No safe moves - this is a losing position, but we must return something
            # Return any valid continuation (will complete word, but we have no choice)
            continuations = self._get_valid_continuations(prefix)
            if continuations:
                return continuations[0]
            return 'a'
        
        # Use minimax to find best move from safe continuations
        score, best_move = self._minimax(prefix, True, max_depth=12)
        
        # Verify best_move is safe (defensive check)
        if best_move is not None and best_move in safe:
            # Double-check: ensure this move doesn't complete a word
            new_prefix_check = prefix + best_move
            if not self._completes_word(new_prefix_check):
                return best_move
            # If it completes a word, fall through to fallback (should never happen)
        
        # Fallback: use safe continuations with heuristic
        # Prefer letters that lead to positions with more safe continuations
        # CRITICAL: Only select from safe list, and verify each move doesn't complete a word
        best_letter = None
        best_score = -1000
        
        for letter in safe:
            # Double-check this letter is actually safe
            new_prefix = prefix + letter
            if self._completes_word(new_prefix):
                continue  # Skip this letter - it completes a word
            
            # Count safe continuations from new position
            new_safe = self._get_safe_continuations(new_prefix)
            score = len(new_safe)
            
            # Bonus for positions with many continuations (gives opponent more options to make mistakes)
            total_continuations = len(self._get_valid_continuations(new_prefix))
            score += total_continuations * 0.1
            
            if score > best_score:
                best_score = score
                best_letter = letter
        
        # Return best safe letter, or first safe letter if none found
        if best_letter is not None:
            # Final verification
            if best_letter in safe and not self._completes_word(prefix + best_letter):
                return best_letter
        
        # Return first safe letter as fallback
        if safe:
            for letter in safe:
                if not self._completes_word(prefix + letter):
                    return letter
        
        # Last resort - no safe moves (losing position, must complete word)
        continuations = self._get_valid_continuations(prefix)
        if continuations:
            return continuations[0]
        return 'a'
EOF

