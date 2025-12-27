set -euo pipefail

cat << 'EOF' > /app/output/ghost_agent.py
from __future__ import annotations

import numpy as np

class GhostAgent:
    """Ghost game agent using trie-based winning/losing position analysis."""
    
    def __init__(self):
        """Initialize agent by loading word list and building trie."""
        # Read word list
        with open('/app/wordlist.txt', 'r') as f:
            words = [line.strip().lower() for line in f if line.strip() and len(line.strip()) >= 4]
        
        self.word_set = set(words)
        self.min_word_length = 4
        
        # Build trie structure (no end markers - leaf nodes are end-of-words)
        self.trie = {}
        for word in words:
            node = self.trie
            for char in word:
                if char not in node:
                    node[char] = {}
                node = node[char]
            # Empty dict marks end of word (no continuations)
        
        # Precompute winning moves for each starting letter
        self._precompute_winning_moves()
    
    def _is_end_of_word(self, prefix):
        """Check if prefix is an end-of-word (completes a word ≥4 letters)."""
        return prefix in self.word_set and len(prefix) >= self.min_word_length
    
    def _get_trie_node(self, prefix):
        """Get the trie node for a prefix, or None if invalid."""
        node = self.trie
        for char in prefix:
            if char not in node:
                return None
            node = node[char]
        return node
    
    def _get_valid_continuations(self, prefix):
        """Get all valid letter continuations from trie."""
        node = self._get_trie_node(prefix)
        if node is None:
            return []
        return list(node.keys())
    
    def _is_players_move(self, prefix, player_goes_first):
        """Check if it's the player's move based on prefix length and who goes first."""
        return (player_goes_first and len(prefix) % 2 == 0) or \
               (not player_goes_first and len(prefix) % 2 == 1)
    
    def _winning_moves(self, prefix, player_goes_first):
        """
        Find winning moves from a prefix.
        Returns: dict mapping letters to winning subtrees, or None if no winning moves.
        Algorithm based on: https://www.petertheobald.com/tech/ghost-game-solver/
        """
        # Check if current position is end-of-word (previous player completed it)
        if self._is_end_of_word(prefix):
            # Determine who completed the word based on prefix length
            # If we go first: even length (0,2,4...) = opponent completed, odd (1,3,5...) = we completed
            # If we go second: even length = we completed, odd = opponent completed
            if player_goes_first:
                opponent_completed = (len(prefix) % 2 == 0)
            else:
                opponent_completed = (len(prefix) % 2 == 1)
            
            # If opponent completed word, we win (return empty dict to mark win)
            # If we completed word, we lose (return None)
            return {} if opponent_completed else None
        
        node = self._get_trie_node(prefix)
        if node is None:
            return None  # Invalid prefix
        
        # Check if this is a leaf node (no continuations = end of word path)
        # Note: We already checked if prefix itself is end-of-word above
        # An empty node means no continuations exist (end of word path)
        if not node:
            # This prefix has no continuations - previous player completed a word
            # Determine who completed based on prefix length
            if player_goes_first:
                opponent_completed = (len(prefix) % 2 == 0)
            else:
                opponent_completed = (len(prefix) % 2 == 1)
            return {} if opponent_completed else None
        
        is_player_move = self._is_players_move(prefix, player_goes_first)
        result_node = {}
        
        for letter in node.keys():
            new_prefix = prefix + letter
            sub_node = node[letter]
            
            # Check if adding this letter completes a word
            if self._is_end_of_word(new_prefix):
                # If it's opponent's move and they complete word, we win
                if not is_player_move:
                    result_node[letter] = {}
                # If it's our move and we complete word, skip (losing move)
                continue
            
            # Check if this is a leaf (no continuations = end of word path)
            if not sub_node:
                # This leads to an end-of-word
                # If opponent's move, they complete word -> we win
                if not is_player_move:
                    result_node[letter] = {}
                # If our move, we complete word -> skip
                continue
            
            # Recursively check if this branch leads to winning positions
            sub_result = self._winning_moves(new_prefix, player_goes_first)
            
            if is_player_move:
                # Player's move: if ANY branch wins, choose it
                if sub_result is not None:
                    result_node[letter] = sub_result
            else:
                # Opponent's move: if ANY branch loses, this is dangerous (skip entire prefix)
                if sub_result is None:
                    return None  # Found losing branch, this prefix is dangerous
                result_node[letter] = sub_result
        
        # Return winning moves if any found
        return result_node if result_node else None
    
    def _best_word(self, winning_trie, prefix):
        """
        Choose the best word from winning moves.
        Best is defined as: fewest words, shortest word, alphabetically first.
        """
        if not winning_trie:
            return None
        
        best_letter = None
        best_count = float('inf')
        best_shortest = float('inf')
        best_alpha = None
        
        for letter in winning_trie.keys():
            # Count words in this branch
            words_in_branch = self._count_words(winning_trie[letter], prefix + letter)
            shortest = self._shortest_word(winning_trie[letter], prefix + letter)
            alpha_first = self._alpha_first_word(winning_trie[letter], prefix + letter)
            
            # Compare: fewer words is better, then shorter, then alphabetically first
            if (words_in_branch < best_count or
                (words_in_branch == best_count and shortest < best_shortest) or
                (words_in_branch == best_count and shortest == best_shortest and 
                 (best_alpha is None or alpha_first < best_alpha))):
                best_count = words_in_branch
                best_shortest = shortest
                best_alpha = alpha_first
                best_letter = letter
        
        return best_letter
    
    def _count_words(self, node, prefix):
        """Count total words in a subtree."""
        if not node:
            return 1  # This is a word
        count = 0
        for letter in node.keys():
            count += self._count_words(node[letter], prefix + letter)
        return count
    
    def _shortest_word(self, node, prefix):
        """Find shortest word in subtree."""
        if not node:
            return len(prefix)
        shortest = float('inf')
        for letter in node.keys():
            length = self._shortest_word(node[letter], prefix + letter)
            shortest = min(shortest, length)
        return shortest
    
    def _alpha_first_word(self, node, prefix):
        """Find alphabetically first word in subtree."""
        if not node:
            return prefix
        first = None
        for letter in sorted(node.keys()):
            word = self._alpha_first_word(node[letter], prefix + letter)
            if first is None or word < first:
                first = word
        return first
    
    def _precompute_winning_moves(self):
        """Precompute winning moves for each starting letter."""
        self.winning_first = {}  # When agent goes first
        self.winning_second = {}  # When agent goes second
        
        for letter in 'abcdefghijklmnopqrstuvwxyz':
            if letter in self.trie:
                # Agent goes first
                winning = self._winning_moves(letter, player_goes_first=True)
                if winning:
                    self.winning_first[letter] = winning
                
                # Agent goes second (opponent goes first)
                winning = self._winning_moves(letter, player_goes_first=False)
                if winning:
                    self.winning_second[letter] = winning
    
    def select_letter(self, prefix: str) -> str:
        """
        Select the best letter to play given the current prefix.
        
        Args:
            prefix: Current word prefix (may be empty)
            
        Returns:
            Single lowercase letter
        """
        prefix = prefix.lower()
        
        # Handle empty prefix (first move)
        if not prefix:
            # Try to find a winning starting letter (when we go first)
            for letter in sorted(self.winning_first.keys()):
                if letter in self.trie:
                    return letter
            # Fallback to any valid letter
            for letter in 'abcdefghijklmnopqrstuvwxyz':
                if letter in self.trie:
                    return letter
            return 'a'
        
        # Try both possibilities (we go first or second) and pick best
        # If prefix length is even: could be our turn (we go first) or opponent's turn (we go second)
        # If prefix length is odd: could be opponent's turn (we go first) or our turn (we go second)
        
        winning_first = None
        winning_second = None
        
        if len(prefix) % 2 == 0:
            # Even length: try we go first (our turn)
            winning_first = self._winning_moves(prefix, player_goes_first=True)
        else:
            # Odd length: try we go second (our turn)
            winning_second = self._winning_moves(prefix, player_goes_first=False)
        
        # Also try the other possibility to see if it gives better moves
        if winning_first is None:
            winning_first = self._winning_moves(prefix, player_goes_first=True)
        if winning_second is None:
            winning_second = self._winning_moves(prefix, player_goes_first=False)
        
        # Prefer winning moves from either scenario
        if winning_first:
            best_letter = self._best_word(winning_first, prefix)
            if best_letter:
                return best_letter
        
        if winning_second:
            best_letter = self._best_word(winning_second, prefix)
            if best_letter:
                return best_letter
        
        # No winning moves - choose any safe continuation
        valid = self._get_valid_continuations(prefix)
        safe = [l for l in valid if not self._is_end_of_word(prefix + l)]
        
        if safe:
            # Return first safe letter
            return safe[0]
        
        # No safe moves - must complete word (losing position)
        if valid:
            return valid[0]
        
        # No valid moves - return default
        return 'a'
EOF

