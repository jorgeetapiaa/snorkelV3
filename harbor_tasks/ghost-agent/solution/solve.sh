set -euo pipefail

cat << 'EOF' > /app/output/ghost_agent.py
from __future__ import annotations
import numpy as np  # Allowed import; not strictly required but permitted

class GhostAgent:
    def __init__(self):
        # Build trie from the word list. File I/O must occur directly here.
        path = '/app/wordlist.txt'
        words = []
        f = open(path, 'r', encoding='utf-8')
        try:
            for line in f:
                w = line.strip().lower()
                if not w:
                    continue
                # Only accept alphabetic words of length >= 4
                # The file is guaranteed lowercase and len>=4, but we filter defensively
                if len(w) >= 4 and w.isalpha():
                    words.append(w)
        finally:
            f.close()

        # Trie data structures
        # children[node][c] = index of child node for letter c, or -1 if none
        self.children = []  # list of lists of 26 ints
        self.term = []      # terminal flag: a word ends at this node
        self.depth = []     # depth from root (number of letters in prefix)

        def new_node(d: int) -> int:
            self.children.append([-1] * 26)
            self.term.append(False)
            self.depth.append(d)
            return len(self.children) - 1

        root = new_node(0)

        # Insert words into trie
        for w in words:
            node = root
            d = 0
            for ch in w:
                idx = ord(ch) - 97
                if idx < 0 or idx >= 26:
                    node = -1
                    break
                nxt = self.children[node][idx]
                if nxt == -1:
                    nxt = new_node(d + 1)
                    self.children[node][idx] = nxt
                node = nxt
                d += 1
            if node != -1:
                self.term[node] = True

        n = len(self.children)
        self.win = [False] * n          # win[node] = can current player to move at node force a win under legal moves
        self.best = [-1] * n            # best[node] = letter index (0-25) to play from node
        self._computed = [False] * n    # memo for DFS

        # Precompute using DFS from root, but we will handle all reachable nodes during traversal
        self._dfs_compute(root)

        # For robustness: compute for any disconnected nodes (shouldn't exist), but just in case
        for i in range(n):
            if not self._computed[i]:
                self._dfs_compute(i)

        self.root = root

    def _dfs_compute(self, node: int):
        if self._computed[node]:
            return
        # Gather children info
        legal_children = []  # children that do not immediately complete a word (word length >= 4)
        any_child = []       # all existing children
        for li in range(26):
            child = self.children[node][li]
            if child == -1:
                continue
            any_child.append((li, child))
            # A move to 'child' is illegal if it completes a word of length >= 4
            # i.e., child is terminal and depth(child) >= 4
            if not (self.term[child] and self.depth[child] >= 4):
                legal_children.append((li, child))

        # Post-order: ensure children computed first
        for _, ch in legal_children:
            if not self._computed[ch]:
                self._dfs_compute(ch)

        # Determine win/lose and best move
        if len(legal_children) == 0:
            # No legal moves: current player loses.
            self.win[node] = False
            # Choose a completing move if available (valid prefix) to stay valid; else no move
            if any_child:
                # pick lexicographically smallest available child
                any_child.sort(key=lambda x: x[0])
                self.best[node] = any_child[0][0]
            else:
                # No children at all: invalid prefix state (shouldn't happen in normal play).
                self.best[node] = -1
        else:
            # Try to find a move that forces opponent into a losing state
            winning_letter = -1
            # Sort to make move selection deterministic and simple
            legal_children.sort(key=lambda x: x[0])
            for li, ch in legal_children:
                if not self.win[ch]:
                    winning_letter = li
                    break
            if winning_letter != -1:
                self.win[node] = True
                self.best[node] = winning_letter
            else:
                # All legal moves lead to positions that are winning for the next player -> current loses
                self.win[node] = False
                # Still choose a legal move deterministically (lexicographically first)
                self.best[node] = legal_children[0][0]

        self._computed[node] = True

    def select_letter(self, prefix: str) -> str:
        # Traverse to the node for the given prefix
        node = self.root
        for ch in prefix:
            li = ord(ch) - 97
            if li < 0 or li >= 26:
                # Unexpected character; fall back to root move
                return chr((self.best[self.root] if self.best[self.root] != -1 else 0) + 97)
            nxt = self.children[node][li]
            if nxt == -1:
                # Invalid prefix provided; choose a valid move from root
                return chr((self.best[self.root] if self.best[self.root] != -1 else 0) + 97)
            node = nxt

        # Choose the precomputed best move from this node
        move_idx = self.best[node]
        if move_idx == -1:
            # No valid continuation from this prefix (shouldn't happen in regular gameplay), default from root
            move_idx = self.best[self.root] if self.best[self.root] != -1 else 0
        return chr(move_idx + 97)
EOF
