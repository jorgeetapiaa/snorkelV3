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
        
        # Initialize cache for winning moves
        self.winning_cache = {}
        
        # Precompute winning moves for each starting letter and common prefixes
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
        # Check cache first
        cache_key = (prefix, player_goes_first)
        if cache_key in self.winning_cache:
            return self.winning_cache[cache_key]
        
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
            result = {} if opponent_completed else None
            self.winning_cache[cache_key] = result
            return result
        
        node = self._get_trie_node(prefix)
        if node is None:
            result = None
            self.winning_cache[cache_key] = result
            return result
        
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
            result = {} if opponent_completed else None
            self.winning_cache[cache_key] = result
            return result
        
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
        result = result_node if result_node else None
        self.winning_cache[cache_key] = result
        return result
    
    def _calculate_win_depth(self, node, prefix):
        """Calculate minimum depth to win from this position."""
        if not node:
            return 0  # Immediate win
        
        min_depth = float('inf')
        for letter in node.keys():
            depth = 1 + self._calculate_win_depth(node[letter], prefix + letter)
            min_depth = min(min_depth, depth)
        
        return min_depth if min_depth != float('inf') else 0
    
    def _best_word(self, winning_trie, prefix):
        """
        Choose the best word from winning moves.
        Enhanced: considers depth to exploit opponent's limited lookahead.
        Best is defined as: fewer words, shorter word, alphabetically first, deeper wins.
        """
        if not winning_trie:
            return None
        
        best_letter = None
        best_count = float('inf')
        best_shortest = float('inf')
        best_alpha = None
        best_depth = -1
        
        for letter in winning_trie.keys():
            # Count words in this branch
            words_in_branch = self._count_words(winning_trie[letter], prefix + letter)
            shortest = self._shortest_word(winning_trie[letter], prefix + letter)
            alpha_first = self._alpha_first_word(winning_trie[letter], prefix + letter)
            depth = self._calculate_win_depth(winning_trie[letter], prefix + letter)
            
            # Prefer deeper wins (harder for opponent with limited depth to see)
            # Compare: fewer words is better, then shorter, then alphabetically first, then deeper
            if (words_in_branch < best_count or
                (words_in_branch == best_count and shortest < best_shortest) or
                (words_in_branch == best_count and shortest == best_shortest and 
                 (best_alpha is None or alpha_first < best_alpha)) or
                (words_in_branch == best_count and shortest == best_shortest and
                 best_alpha == alpha_first and depth > best_depth)):
                best_count = words_in_branch
                best_shortest = shortest
                best_alpha = alpha_first
                best_depth = depth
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
    
    def _get_safe_continuations(self, prefix):
        """Get continuations that don't complete words ≥4 letters."""
        safe = []
        valid = self._get_valid_continuations(prefix)
        for letter in valid:
            new_prefix = prefix + letter
            if not self._is_end_of_word(new_prefix):
                safe.append(letter)
        return safe
    
    def _heuristic_best_move(self, prefix):
        """Choose best move when no winning moves available."""
        valid = self._get_valid_continuations(prefix)
        safe = [l for l in valid if not self._is_end_of_word(prefix + l)]
        
        if not safe:
            return valid[0] if valid else 'a'
        
        # Choose move that minimizes opponent's safe options
        best_letter = None
        best_score = float('inf')
        
        for letter in safe:
            new_prefix = prefix + letter
            opponent_safe = self._get_safe_continuations(new_prefix)
            # Fewer safe moves for opponent = better for us
            score = len(opponent_safe)
            
            # Also prefer moves that give us more options later
            our_options = len(self._get_valid_continuations(new_prefix))
            score -= our_options * 0.1  # Bonus for more options
            
            if score < best_score:
                best_score = score
                best_letter = letter
        
        return best_letter if best_letter else safe[0]
    
    def _exploit_opponent_depth(self, prefix, player_goes_first):
        """Find moves that exploit opponent's limited depth (4 moves)."""
        winning = self._winning_moves(prefix, player_goes_first)
        if winning:
            # Among winning moves, prefer ones that are deeper than opponent can see
            best_letter = None
            max_depth = -1
            
            for letter in winning.keys():
                depth = self._calculate_win_depth(winning[letter], prefix + letter)
                if depth > max_depth and depth > 4:  # Deeper than opponent can see
                    max_depth = depth
                    best_letter = letter
            
            if best_letter:
                return best_letter
        
        return None
    
    def _precompute_winning_moves(self):
        """Precompute winning moves for each starting letter and common prefixes."""
        self.winning_first = {}  # When agent goes first
        self.winning_second = {}  # When agent goes second
        
        # Precompute for all single letters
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
        
        # Precompute for common 2-letter prefixes (vowels are common)
        for letter1 in 'aeiou':
            if letter1 in self.trie:
                for letter2 in list(self.trie[letter1].keys())[:5]:  # Limit to first 5 to avoid too much computation
                    prefix = letter1 + letter2
                    self._winning_moves(prefix, player_goes_first=True)
                    self._winning_moves(prefix, player_goes_first=False)
    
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
        # Strategy: Check which assumption gives us winning moves
        
        # Try assuming we go first
        winning_as_first = self._winning_moves(prefix, player_goes_first=True)
        # Try assuming we go second
        winning_as_second = self._winning_moves(prefix, player_goes_first=False)
        
        # Prefer the one that gives us winning moves
        if winning_as_first:
            # Try to exploit opponent's limited depth
            exploit_letter = self._exploit_opponent_depth(prefix, player_goes_first=True)
            if exploit_letter:
                return exploit_letter
            
            best_letter = self._best_word(winning_as_first, prefix)
            if best_letter:
                return best_letter
        
        if winning_as_second:
            # Try to exploit opponent's limited depth
            exploit_letter = self._exploit_opponent_depth(prefix, player_goes_first=False)
            if exploit_letter:
                return exploit_letter
            
            best_letter = self._best_word(winning_as_second, prefix)
            if best_letter:
                return best_letter
        
        # No winning moves - use improved heuristic
        return self._heuristic_best_move(prefix)
EOF

