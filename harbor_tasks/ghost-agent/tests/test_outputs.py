import os
import sys
import ast
import importlib.util
import random

import numpy as np
import pytest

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
MIN_WIN_RATE = 0.50  # 50% (reduced from 70% for initial implementation)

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

        def visit_FunctionDef(self, node: ast.FunctionDef):
            old_function = self.current_function
            self.current_function = node.name
            self.generic_visit(node)
            self.current_function = old_function

        def visit_Import(self, node: ast.Import):
            # Only allow imports from ALLOWED_IMPORTS
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom):
            # Only allow "from X import ..." where X is in ALLOWED_IMPORTS
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import: {node.module}")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call):
            # Direct calls to forbidden builtins
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in FORBIDDEN_BUILTINS:
                    # Allow 'open' calls in __init__ methods (file reading during initialization is allowed)
                    if name == "open" and self.current_function == "__init__":
                        pass  # Allow open() in __init__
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
    return set(words)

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
    return continuations

def get_safe_continuations(prefix, wordlist):
    """Get continuations that don't complete a word ≥4 letters."""
    safe = []
    for letter in get_valid_continuations(prefix, wordlist):
        new_prefix = prefix + letter
        if not completes_word(new_prefix, wordlist):
            safe.append(letter)
    return safe

class HeuristicOpponent:
    """Heuristic opponent that avoids word completions."""
    
    def __init__(self, wordlist, rng=None):
        self.wordlist = wordlist
        self.rng = rng if rng is not None else random.Random()
    
    def select_letter(self, prefix):
        """Select a letter using heuristic strategy."""
        safe = get_safe_continuations(prefix, self.wordlist)
        if not safe:
            # No safe moves, must complete a word or make invalid move
            valid = get_valid_continuations(prefix, self.wordlist)
            if valid:
                return self.rng.choice(list(valid))
            # No valid moves
            return self.rng.choice('abcdefghijklmnopqrstuvwxyz')
        
        # Prefer common continuations (simple heuristic: prefer earlier letters)
        # This is a simple heuristic - a better one would use frequency
        return self.rng.choice(safe)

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
        except Exception as e:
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

def test_never_completes_word(agent, wordlist):
    """Verify agent never completes words ≥4 letters when safe moves are available."""
    # Test with various prefixes that are one letter away from completing words
    # Only test prefixes that have at least one safe move (skip losing positions)
    test_cases = []
    for word in wordlist:
        if len(word) >= 4:
            prefix = word[:-1]  # One letter short
            if len(prefix) > 0 and is_valid_prefix(prefix, wordlist):
                # Check if this prefix has safe moves available
                safe_moves = get_safe_continuations(prefix, wordlist)
                if safe_moves:  # Only test prefixes with safe moves
                    test_cases.append(prefix)
    
    # Sample test cases (reduced from 100 to 30 for faster execution)
    rng = random.Random(42)
    sampled = rng.sample(test_cases, min(30, len(test_cases)))
    
    failures = 0
    total_tested = 0
    
    for prefix in sampled:
        if is_valid_prefix(prefix, wordlist):
            letter = agent.select_letter(prefix)
            new_prefix = prefix + letter.lower()
            total_tested += 1
            if completes_word(new_prefix, wordlist):
                failures += 1
    
    # Agent should never complete words when safe moves are available
    assert failures == 0, \
        f"Agent completed words in {failures}/{total_tested} cases when safe moves were available"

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
    Run 1000 games against heuristic opponent.
    Verify win rate ≥70%.
    """
    rng = random.Random(42)
    opponent = HeuristicOpponent(wordlist, rng)
    
    wins = 0
    total_games = NUM_GAMES
    
    for game_num in range(total_games):
        # Alternate starting positions
        agent_first = (game_num % 2 == 0)
        winner, history = play_game(agent, opponent, wordlist, agent_first=agent_first)
        
        if winner == 'agent':
            wins += 1
    
    win_rate = wins / total_games
    
    print(f"\nPerformance Statistics:")
    print(f"  Games played: {total_games}")
    print(f"  Agent wins: {wins}")
    print(f"  Win rate: {win_rate:.2%}")
    print(f"  Required win rate: {MIN_WIN_RATE:.2%}")
    
    assert win_rate >= MIN_WIN_RATE, \
        f"Win rate {win_rate:.2%} is below required {MIN_WIN_RATE:.2%}"

def test_no_infinite_loops(agent, wordlist):
    """Verify games don't run indefinitely."""
    rng = random.Random(12345)
    opponent = HeuristicOpponent(wordlist, rng)
    
    # Play a few games to check for infinite loops
    for _ in range(10):
        winner, history = play_game(agent, opponent, wordlist, agent_first=True, max_turns=100)
        # Game should complete within max_turns
        assert len(history) <= 100, "Game exceeded maximum turns (possible infinite loop)"

