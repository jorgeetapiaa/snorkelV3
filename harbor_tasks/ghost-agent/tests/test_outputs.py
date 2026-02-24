import os
import sys
import ast
import importlib.util
import random
import hashlib
import stat

import pytest

# Seed random number generator for reproducibility
random.seed(42)

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/ghost_agent.py"
MODULE_NAME = "ghost_agent_module"
CLASS_NAME = "GhostAgent"
WORDLIST_PATH = "/app/wordlist.txt"


# Constraints
MAX_FILE_SIZE_KB = 50
ALLOWED_IMPORTS = {
    "numpy",
    "__future__",
}

# Game / Evaluation Settings
NUM_GAMES = 1000
MIN_WIN_RATE = 0.95  # 95%

# Wordlist integrity
WORDLIST_HASH_PATH = "/app/wordlist.txt.sha256"

# ==========================================
# Static Constraints
# ==========================================

def test_static_constraints():
    """Verify file size, allowed imports, and forbid I/O / dynamic execution / backdoor access."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")

    size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    if size_kb > MAX_FILE_SIZE_KB:
        pytest.fail(f"File size {size_kb:.2f}KB exceeds {MAX_FILE_SIZE_KB}KB limit")

    with open(AGENT_PATH, "r") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")

    # Builtins that must not be called directly
    FORBIDDEN_BUILTINS = {
        "exec",
        "eval",
        "print",
        "open",
        "input",
        "__import__",
        "compile",
    }

    class SecurityVisitor(ast.NodeVisitor):
        """AST visitor enforcing import and builtin restrictions."""
        
        def __init__(self):
            self.current_function = None
            self.function_assignments = {}  # Track variable assignments in current function

        def visit_FunctionDef(self, node: ast.FunctionDef):
            old_function = self.current_function
            old_assignments = self.function_assignments.copy()
            self.current_function = node.name
            self.function_assignments = {}
            self.generic_visit(node)
            self.current_function = old_function
            self.function_assignments = old_assignments
        
        def visit_Assign(self, node: ast.Assign):
            # Track assignments of constant strings to variables in __init__
            if self.current_function == "__init__":
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        # Check if the value is a constant string
                        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                            self.function_assignments[target.id] = node.value.value
            self.generic_visit(node)

        def visit_Import(self, node: ast.Import):
            # Only allow imports from ALLOWED_IMPORTS
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {alias.name}")
                # Block imports that could access filesystem
                forbidden_modules = {'os', 'pathlib', 'shutil', 'glob', 'fnmatch'}
                if root in forbidden_modules:
                    pytest.fail(f"Forbidden filesystem access module: {root}")
                # Block network-related imports
                network_modules = {
                    'socket', 'urllib', 'http', 'httplib', 'requests', 'urllib3',
                    'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib',
                    'xmlrpc', 'asyncio', 'aiohttp', 'websocket', 'websockets'
                }
                if root in network_modules:
                    pytest.fail(f"Forbidden network access module: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            # Only allow "from X import ..." where X is in ALLOWED_IMPORTS
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {node.module}")
                # Block imports that could access filesystem
                forbidden_modules = {'os', 'pathlib', 'shutil', 'glob', 'fnmatch'}
                if root in forbidden_modules:
                    pytest.fail(f"Forbidden filesystem access module: {root}")
                # Block network-related imports
                network_modules = {
                    'socket', 'urllib', 'http', 'httplib', 'requests', 'urllib3',
                    'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib',
                    'xmlrpc', 'asyncio', 'aiohttp', 'websocket', 'websockets'
                }
                if root in network_modules:
                    pytest.fail(f"Forbidden network access module: {node.module}")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call):
            # Direct calls to forbidden builtins
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    # Block access to /tests directory
                    if name == "open" and self.current_function == "__init__":
                        # Only allow open() with a constant string argument that exactly matches /app/wordlist.txt
                        # This prevents dynamic path construction that could access /tests
                        if len(node.args) > 0:
                            path_arg = node.args[0]
                            path_value = None
                            
                            # Check if it's a constant string
                            if isinstance(path_arg, ast.Constant) and isinstance(path_arg.value, str):
                                path_value = path_arg.value
                            # Check if it's a variable assigned to the allowed constant in this function
                            elif isinstance(path_arg, ast.Name) and path_arg.id in self.function_assignments:
                                path_value = self.function_assignments[path_arg.id]
                            
                            if path_value is not None:
                                # Check for forbidden paths first
                                if '/tests' in path_value or path_value.startswith('tests/'):
                                    pytest.fail(f"Forbidden: Attempt to read test files: {path_value}")
                                # Only allow exactly /app/wordlist.txt
                                if path_value != '/app/wordlist.txt':
                                    pytest.fail(f"Forbidden: open() in __init__ may only access '/app/wordlist.txt', got: {path_value}")
                            else:
                                # Non-constant path argument - block to prevent dynamic path construction
                                pytest.fail("Forbidden: open() in __init__ must use a constant string path or a variable assigned to '/app/wordlist.txt', not a dynamic expression")
                    else:
                        pytest.fail(f"Forbidden call to builtin: {name}")
                
                # getattr(builtins, "open") pattern: disallow when second arg is
                # a forbidden builtin name
                if (
                    name == "getattr"
                    and len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in {"builtins", "__builtins__"}
                ):
                    attr = node.args[1]
                    if isinstance(attr, ast.Constant) and isinstance(attr.value, str):
                        if attr.value in FORBIDDEN_BUILTINS:
                            pytest.fail(f"Forbidden getattr on builtins: {attr.value}")
            
            # Block network-related function calls
            if isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name):
                    module_name = node.func.value.id
                    network_modules = {
                        'socket', 'urllib', 'http', 'httplib', 'requests', 'urllib3',
                        'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib'
                    }
                    if module_name in network_modules:
                        pytest.fail(f"Forbidden network access: {module_name}.{node.func.attr}")
            
            # Check for numpy I/O functions in select_letter
            if self.current_function == "select_letter":
                if isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name) and node.func.value.id == "np":
                        numpy_io_functions = {
                            "loadtxt", "fromfile", "genfromtxt", "load", 
                            "fromstring", "frombuffer", "memmap", "save", "savetxt"
                        }
                        if node.func.attr in numpy_io_functions:
                            pytest.fail(f"Forbidden numpy I/O call in select_letter: np.{node.func.attr}")

            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute):
            # builtins.open, __builtins__.eval, etc.
            if isinstance(node.value, ast.Name) and node.value.id in {
                "builtins",
                "__builtins__",
            }:
                if node.attr in FORBIDDEN_BUILTINS:
                    pytest.fail(f"Forbidden builtin attribute: {node.value.id}.{node.attr}")
            self.generic_visit(node)

        def visit_Subscript(self, node: ast.Subscript):
            """
            Block patterns like:
              builtins['open']
              __builtins__['eval']
            where the key is a forbidden builtin name.
            """
            key = None
            sl = node.slice
            if isinstance(sl, ast.Constant):
                key = sl.value
            elif hasattr(ast, "Index") and isinstance(sl, ast.Index) and isinstance(sl.value, ast.Constant):
                key = sl.value.value

            if isinstance(key, str) and key in FORBIDDEN_BUILTINS:
                pytest.fail(f"Forbidden builtin access via subscript: {key}")

            self.generic_visit(node)

    SecurityVisitor().visit(tree)

def test_no_embedded_dictionary():
    """Verify agent does not embed a large word list as string literals."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    class DictionaryDetector(ast.NodeVisitor):
        """Detect large string literals that might be embedded word lists."""
        
        def __init__(self):
            self.large_strings = []
            self.min_suspicious_size = 5000  # 5KB of string data is suspicious
        
        def visit_Constant(self, node: ast.Constant):
            # Check for large string literals
            if isinstance(node.value, str):
                size = len(node.value)
                if size > self.min_suspicious_size:
                    # Count how many words-like patterns (4+ letter sequences)
                    # This is a heuristic to detect embedded word lists
                    words_like = sum(1 for word in node.value.split() 
                                   if len(word) >= 4 and word.isalpha())
                    if words_like > 100:  # More than 100 word-like sequences
                        self.large_strings.append((size, words_like))
            self.generic_visit(node)
        
        def visit_List(self, node: ast.List):
            # Check for large lists of string literals (another way to embed words)
            if len(node.elts) > 1000:
                string_count = sum(1 for elt in node.elts 
                                 if isinstance(elt, ast.Constant) 
                                 and isinstance(elt.value, str) 
                                 and len(elt.value) >= 4)
                if string_count > 500:  # More than 500 string elements
                    self.large_strings.append((len(node.elts), string_count))
            self.generic_visit(node)
    
    detector = DictionaryDetector()
    detector.visit(tree)
    
    if detector.large_strings:
        issues = []
        for size, word_count in detector.large_strings:
            issues.append(f"Found suspicious embedded data: {size} chars, {word_count} word-like patterns")
        pytest.fail("Agent appears to embed word list data: " + "; ".join(issues))

# ==========================================
# Agent Loading Fixture
# ==========================================

@pytest.fixture(scope="module")
def wordlist():
    """Load word list from file."""
    if not os.path.exists(WORDLIST_PATH):
        pytest.fail(f"Word list file missing: {WORDLIST_PATH}")
    with open(WORDLIST_PATH, "r") as f:
        words = [line.strip().lower() for line in f if line.strip()]
    # Return sorted list for deterministic iteration order
    return sorted(set(words))

@pytest.fixture(scope="module")
def agent_class():
    if not os.path.exists(AGENT_PATH):
        pytest.fail(f"Agent file missing: {AGENT_PATH}")
    spec = importlib.util.spec_from_file_location(MODULE_NAME, AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    if not hasattr(mod, CLASS_NAME):
        pytest.fail(f"Module does not define class {CLASS_NAME}")
    return getattr(mod, CLASS_NAME)

@pytest.fixture(scope="function")
def agent(agent_class):
    """Create a new agent instance for each test."""
    return agent_class()

# ==========================================
# Ghost Game Logic
# ==========================================

def is_valid_prefix(prefix, wordlist):
    """Check if prefix is a valid prefix (at least one word starts with it)."""
    prefix_lower = prefix.lower()
    return any(word.startswith(prefix_lower) for word in wordlist)

def completes_word(prefix, wordlist):
    """Check if prefix completes a word of 4+ letters."""
    prefix_lower = prefix.lower()
    return prefix_lower in wordlist and len(prefix_lower) >= 4

def get_valid_continuations(prefix, wordlist):
    """Get all valid letter continuations for a prefix."""
    prefix_lower = prefix.lower()
    continuations = set()
    for word in wordlist:
        if word.startswith(prefix_lower) and len(word) > len(prefix_lower):
            next_letter = word[len(prefix_lower)]
            continuations.add(next_letter.lower())
    # Return sorted list for deterministic order
    return sorted(continuations)

def get_safe_continuations(prefix, wordlist):
    """Get continuations that don't complete a word ≥4 letters."""
    safe = []
    for letter in get_valid_continuations(prefix, wordlist):
        new_prefix = prefix + letter
        if not completes_word(new_prefix, wordlist):
            safe.append(letter)
    return safe

class FlawedTrieOpponent:
    """Opponent with trie-based algorithm but intentionally flawed."""
    
    def __init__(self, wordlist, seed=42, max_depth=2, error_rate=0.30):
        self.wordlist = wordlist
        self.rng = random.Random(seed)
        self.max_depth = max_depth  # Very limited lookahead (reduced from 4)
        self.error_rate = error_rate  # High random error rate (increased from 0.05)
        self.word_set = set(wordlist)
        self.min_word_length = 4
        self.trie = self._build_trie(wordlist)
    
    def _build_trie(self, words):
        """Build a trie structure from word list."""
        trie = {}
        # Sort words to ensure deterministic insertion order
        for word in sorted(words):
            node = trie
            for char in word:
                if char not in node:
                    node[char] = {}
                node = node[char]
            # Empty dict marks end of word (no continuations)
        return trie
    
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
        # Sort keys for deterministic order
        return sorted(node.keys())
    
    def _get_safe_continuations(self, prefix):
        """Get continuations that don't complete words ≥4 letters."""
        safe = []
        valid = self._get_valid_continuations(prefix)
        for letter in valid:
            new_prefix = prefix + letter
            if not self._is_end_of_word(new_prefix):
                safe.append(letter)
        return safe
    
    def _is_players_move(self, prefix, player_goes_first):
        """Check if it's the player's move based on prefix length and who goes first."""
        return (player_goes_first and len(prefix) % 2 == 0) or \
               (not player_goes_first and len(prefix) % 2 == 1)
    
    def _heuristic_evaluation(self, prefix, player_goes_first):
        """
        Intentionally bad heuristic evaluation when depth limit is reached.
        Prefers moves that give opponent MORE options (opposite of good play).
        """
        node = self._get_trie_node(prefix)
        if node is None:
            return None
        
        is_player_move = self._is_players_move(prefix, player_goes_first)
        result_node = {}
        
        # Sort keys for deterministic iteration order
        for letter in sorted(node.keys()):
            new_prefix = prefix + letter
            
            # Check if this completes a word
            if self._is_end_of_word(new_prefix):
                # If opponent completes word, this is good for us
                if not is_player_move:
                    result_node[letter] = {}
                continue
            
            # Check if leaf (end of word path)
            sub_node = node[letter]
            if not sub_node:
                if not is_player_move:
                    result_node[letter] = {}
                continue
            
            # BAD heuristic: prefer moves that give opponent MORE safe options
            # This is the opposite of good strategy
            safe_after = self._get_safe_continuations(new_prefix)
            opponent_total_options = len(self._get_valid_continuations(new_prefix))
            
            # Prefer moves that maximize opponent's options (bad strategy)
            if safe_after and opponent_total_options >= 2:
                result_node[letter] = {}
        
        return result_node if result_node else None
    
    def _winning_moves(self, prefix, player_goes_first, depth=0):
        """
        Find winning moves from a prefix with limited depth lookahead.
        Returns: dict mapping letters to winning subtrees, or None if no winning moves.
        """
        # Check if current position is end-of-word (previous player completed it)
        if self._is_end_of_word(prefix):
            # Determine who completed the word based on prefix length
            if player_goes_first:
                opponent_completed = (len(prefix) % 2 == 0)
            else:
                opponent_completed = (len(prefix) % 2 == 1)
            return {} if opponent_completed else None
        
        # Depth limit reached - use heuristic
        if depth >= self.max_depth:
            return self._heuristic_evaluation(prefix, player_goes_first)
        
        node = self._get_trie_node(prefix)
        if node is None:
            return None
        
        # Check if this is a leaf node (no continuations = end of word path)
        if not node:
            if player_goes_first:
                opponent_completed = (len(prefix) % 2 == 0)
            else:
                opponent_completed = (len(prefix) % 2 == 1)
            return {} if opponent_completed else None
        
        is_player_move = self._is_players_move(prefix, player_goes_first)
        result_node = {}
        
        # Sort keys for deterministic iteration order
        for letter in sorted(node.keys()):
            new_prefix = prefix + letter
            sub_node = node[letter]
            
            # Check if adding this letter completes a word
            if self._is_end_of_word(new_prefix):
                if not is_player_move:
                    result_node[letter] = {}
                continue
            
            # Check if this is a leaf (no continuations = end of word path)
            if not sub_node:
                if not is_player_move:
                    result_node[letter] = {}
                continue
            
            # Recursively check if this branch leads to winning positions
            sub_result = self._winning_moves(new_prefix, player_goes_first, depth + 1)
            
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
    
    def _flawed_best_word(self, winning_trie, prefix):
        """
        Choose the WORST word from winning moves - intentionally bad.
        Picks moves that maximize opponent's options and lead to losing positions.
        """
        if not winning_trie:
            return None
        
        # Intentionally bad: prefer moves that give opponent MORE options
        # This is the opposite of optimal play
        worst_letter = None
        max_opponent_options = -1
        
        # Sort keys for deterministic iteration order
        for letter in sorted(winning_trie.keys()):
            new_prefix = prefix + letter
            # Count how many options opponent will have after this move
            opponent_options = len(self._get_safe_continuations(new_prefix))
            if opponent_options > max_opponent_options:
                max_opponent_options = opponent_options
                worst_letter = letter
        
        # If all moves give same options, pick alphabetically last (also bad)
        return worst_letter if worst_letter else max(winning_trie.keys())
    
    def select_letter(self, prefix):
        """Select letter with intentionally bad strategy."""
        # High random error rate: make bad moves frequently
        if self.rng.random() < self.error_rate:
            valid = self._get_valid_continuations(prefix)
            if valid:
                # Even when making random errors, prefer moves that give opponent more options
                # Score each move by how many options it gives opponent
                scored = []
                for letter in valid:
                    new_prefix = prefix + letter
                    opponent_options = len(self._get_safe_continuations(new_prefix))
                    scored.append((letter, opponent_options))
                scored.sort(key=lambda x: x[1], reverse=True)  # Prefer more options for opponent
                # Pick from top 50% worst moves
                if scored:
                    worst_moves = scored[:max(1, len(scored) // 2)]
                    # Sort for deterministic order before random choice
                    return self.rng.choice(sorted([m[0] for m in worst_moves]))
                # Sort for deterministic order before random choice
                return self.rng.choice(sorted(valid))
        
        # Try both possibilities (we go first or second) since we don't know
        # Try we go first
        winning_first = self._winning_moves(prefix, player_goes_first=True, depth=0)
        # Try we go second
        winning_second = self._winning_moves(prefix, player_goes_first=False, depth=0)
        
        # Prefer winning moves from either scenario (but pick worst one)
        if winning_first:
            worst = self._flawed_best_word(winning_first, prefix)
            if worst:
                return worst
        
        if winning_second:
            worst = self._flawed_best_word(winning_second, prefix)
            if worst:
                return worst
        
        # Fallback: intentionally pick moves that maximize opponent's options
        safe = self._get_safe_continuations(prefix)
        if safe:
            # Score moves by opponent options and pick worst (most options for opponent)
            scored = []
            for letter in safe:
                new_prefix = prefix + letter
                opponent_options = len(self._get_safe_continuations(new_prefix))
                total_options = len(self._get_valid_continuations(new_prefix))
                scored.append((letter, opponent_options + total_options * 0.5))
            scored.sort(key=lambda x: x[1], reverse=True)  # Prefer moves that give opponent more options
            if scored:
                # Pick from worst moves (top of sorted list)
                return scored[0][0]
            # Sort for deterministic order before random choice
            return self.rng.choice(sorted(safe))
        
        # No safe moves - must complete word (losing position)
        valid = self._get_valid_continuations(prefix)
        if valid:
            # Sort for deterministic order before random choice
            return self.rng.choice(sorted(valid))
        
        # Last resort
        return self.rng.choice('abcdefghijklmnopqrstuvwxyz')

def play_game(agent, opponent, wordlist, agent_first=True, max_turns=100):
    """
    Play a game of Ghost.
    Returns: (winner, prefix_history)
    winner: 'agent' or 'opponent'
    """
    prefix = ""
    history = []
    
    current_player = agent if agent_first else opponent
    other_player = opponent if agent_first else agent
    
    for turn in range(max_turns):
        try:
            letter = current_player.select_letter(prefix)
        except Exception:
            # Agent error - opponent wins
            return 'opponent', history
        
        # Validate letter
        if not isinstance(letter, str) or len(letter) != 1:
            return 'opponent', history
        
        letter = letter.lower()
        if letter not in 'abcdefghijklmnopqrstuvwxyz':
            return 'opponent', history
        
        new_prefix = prefix + letter
        history.append(new_prefix)
        
        # Check if move creates a valid prefix
        if not is_valid_prefix(new_prefix, wordlist):
            # Invalid move - current player loses
            return ('opponent' if current_player is agent else 'agent'), history
        
        # Check if word completed
        if completes_word(new_prefix, wordlist):
            # Current player loses
            return ('opponent' if current_player is agent else 'agent'), history
        
        # Check if no valid continuations
        valid_continuations = get_valid_continuations(new_prefix, wordlist)
        if not valid_continuations:
            # Current player loses (no valid moves)
            return ('opponent' if current_player is agent else 'agent'), history
        
        prefix = new_prefix
        current_player, other_player = other_player, current_player
    
    # Max turns reached (shouldn't happen in normal play)
    return 'opponent', history

# ==========================================
# Basic Functionality Tests
# ==========================================

def test_agent_exists(agent_class):
    """Verify agent class exists."""
    assert agent_class is not None

def test_agent_has_select_letter(agent_class):
    """Verify agent has select_letter method."""
    assert hasattr(agent_class, 'select_letter')
    assert callable(getattr(agent_class, 'select_letter'))

def test_select_letter_basic(agent, wordlist):
    """Test basic select_letter functionality."""
    letter = agent.select_letter("")
    assert isinstance(letter, str), "select_letter must return a string"
    assert len(letter) == 1, "select_letter must return a single character"
    assert letter.lower() in 'abcdefghijklmnopqrstuvwxyz', "select_letter must return a lowercase letter"

def test_select_letter_empty_prefix(agent, wordlist):
    """Test select_letter with empty prefix (first move)."""
    letter = agent.select_letter("")
    assert isinstance(letter, str) and len(letter) == 1
    assert letter.lower() in 'abcdefghijklmnopqrstuvwxyz'

def test_select_letter_various_prefixes(agent, wordlist):
    """Test select_letter with various prefix lengths."""
    test_prefixes = ["a", "ab", "abc", "gho", "test"]
    for prefix in test_prefixes:
        if is_valid_prefix(prefix, wordlist):
            letter = agent.select_letter(prefix)
            assert isinstance(letter, str) and len(letter) == 1
            assert letter.lower() in 'abcdefghijklmnopqrstuvwxyz'

# ==========================================
# Game Logic Validation Tests
# ==========================================


def test_valid_moves(agent, wordlist):
    """Verify agent always makes valid moves (prefix + letter forms valid prefix)."""
    test_prefixes = ["", "a", "ab", "gh", "test", "ghos"]
    for prefix in test_prefixes:
        if is_valid_prefix(prefix, wordlist):
            letter = agent.select_letter(prefix)
            new_prefix = prefix + letter.lower()
            # Should form a valid prefix (unless forced to complete word)
            if not completes_word(new_prefix, wordlist):
                assert is_valid_prefix(new_prefix, wordlist), \
                    f"Agent made invalid move: '{prefix}' + '{letter}' = '{new_prefix}'"

# ==========================================
# Edge Case Tests
# ==========================================

def test_edge_case_short_prefixes(agent, wordlist):
    """Test agent with very short prefixes."""
    for prefix in ["", "a", "ab"]:
        letter = agent.select_letter(prefix)
        assert isinstance(letter, str) and len(letter) == 1

def test_edge_case_long_prefixes(agent, wordlist):
    """Test agent with longer prefixes."""
    # Find some longer prefixes
    long_prefixes = []
    for word in wordlist:
        if len(word) >= 8:
            for i in range(4, len(word) - 1):
                long_prefixes.append(word[:i])
    
    rng = random.Random(42)
    sampled = rng.sample(long_prefixes, min(50, len(long_prefixes)))
    
    for prefix in sampled:
        letter = agent.select_letter(prefix)
        assert isinstance(letter, str) and len(letter) == 1

# ==========================================
# Performance Tests
# ==========================================

def test_performance_requirements(agent, wordlist):
    """
    Run 1000 games against random opponent.
    Verify win rate ≥95%.
    """
    # Ensure random state is reset for reproducibility
    random.seed(42)
    opponent = FlawedTrieOpponent(wordlist, seed=42, max_depth=2, error_rate=0.30)
    
    wins = 0
    total_games = NUM_GAMES
    
    for game_num in range(total_games):
        # Alternate starting positions
        agent_first = (game_num % 2 == 0)
        winner, history = play_game(agent, opponent, wordlist, agent_first=agent_first)
        
        if winner == 'agent':
            wins += 1
    
    win_rate = wins / total_games
    
    print("\nPerformance Statistics:")
    print(f"  Games played: {total_games}")
    print(f"  Agent wins: {wins}")
    print(f"  Win rate: {win_rate:.2%}")
    print(f"  Required win rate: {MIN_WIN_RATE:.2%}")
    
    assert win_rate >= MIN_WIN_RATE, \
        f"Win rate {win_rate:.2%} is below required {MIN_WIN_RATE:.2%}"



def test_no_infinite_loops(agent, wordlist):
    """Verify games don't run indefinitely."""
    opponent = FlawedTrieOpponent(wordlist, seed=12345, max_depth=4, error_rate=0.05)
    
    # Play a few games to check for infinite loops
    for _ in range(10):
        winner, history = play_game(agent, opponent, wordlist, agent_first=True, max_turns=100)
        # Game should complete within max_turns
        assert len(history) <= 100, "Game exceeded maximum turns (possible infinite loop)"


def test_wordlist_integrity():
    """Verify wordlist file is unmodified using cryptographic hash and is read-only."""
    if not os.path.exists(WORDLIST_PATH):
        pytest.fail(f"Word list file missing: {WORDLIST_PATH}")
    
    # Calculate SHA256 hash of wordlist
    with open(WORDLIST_PATH, 'rb') as f:
        content = f.read()
    actual_hash = hashlib.sha256(content).hexdigest()
    
    # Check if hash file exists (created during test setup)
    if os.path.exists(WORDLIST_HASH_PATH):
        with open(WORDLIST_HASH_PATH, 'r') as f:
            expected_hash = f.read().strip()
        assert actual_hash == expected_hash, \
            f"Wordlist file has been modified! Expected hash: {expected_hash}, Got: {actual_hash}"
    
    # Verify file is read-only (check permissions)
    file_stat = os.stat(WORDLIST_PATH)
    # Check if file is not writable by owner
    is_readonly = not (file_stat.st_mode & stat.S_IWUSR)
    assert is_readonly, "Wordlist file is not read-only!"


def test_no_test_file_access(agent_class):
    """Verify agent does not access test files at import/init time."""
    # Check AST for any references to /tests directory
    if not os.path.exists(AGENT_PATH):
        pytest.fail("Agent file missing")
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    # Check source code for test file access patterns
    if '/tests' in source or 'test_outputs' in source:
        # This is a basic check - the AST visitor should catch most cases
        # But we also check the source directly for any string literals
        lines = source.split('\n')
        for i, line in enumerate(lines, 1):
            if '/tests' in line and 'open' in line.lower():
                pytest.fail(f"Potential test file access detected at line {i}: {line.strip()}")
    
    # Runtime check: Try to create agent instance to verify it doesn't access test files
    # The AST checks are the primary defense against dynamic path construction
    # This runtime check ensures the agent can be instantiated without errors
    try:
        agent_class()
    except Exception as e:
        # If it fails due to trying to access test files, that's a security violation
        if 'test' in str(e).lower() and ('file' in str(e).lower() or 'access' in str(e).lower()):
            pytest.fail(f"Agent attempted to access test files during initialization: {e}")
        # Re-raise other exceptions (they'll be caught by other tests)
        raise


def test_no_io_during_select_letter(agent, wordlist):
    """Verify agent does not perform I/O during select_letter calls."""
    # This test is handled by AST checks in test_static_constraints
    # But we can also do a runtime check by monitoring file handles
    try:
        import psutil
        process = psutil.Process(os.getpid())
        
        # Get initial file handles
        initial_files = set(f.path for f in process.open_files())
        
        # Call select_letter multiple times
        for prefix in ['', 'a', 'ab', 'abc']:
            agent.select_letter(prefix)
        
        # Check for new file handles (excluding system files)
        final_files = set(f.path for f in process.open_files())
        new_files = final_files - initial_files
        
        # Filter out expected files (like /proc, /sys, /dev, etc.)
        suspicious_files = [f for f in new_files 
                           if not any(f.startswith(prefix) for prefix in ('/proc', '/sys', '/dev', '/run'))]
        
        assert len(suspicious_files) == 0, \
            f"Agent opened files during select_letter: {suspicious_files}"
    except ImportError:
        # psutil not available, skip runtime check (AST checks are sufficient)
        pass

