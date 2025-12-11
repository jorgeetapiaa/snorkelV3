#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

# Create output directory if it doesn't exist
mkdir -p /app/output

# Create the Python solver file
cat > /app/output/word_puzzle_solver.py << 'EOF'
import json
import os
from typing import List, Dict, Set


def is_solvable_extended(words: List[str], result: str) -> Dict[str, Dict[str, List[int]]]:
    """
    Find all possible digit assignments for each character in a verbal arithmetic puzzle
    for all four arithmetic operations.
    
    Args:
        words: A list of strings representing operands.
        result: A string representing the result word.
    
    Returns:
        A dictionary with keys "add", "subtract", "multiply", and "divide". Each value is
        a dictionary mapping each character to a sorted list of all possible digits it can
        map to across all valid solutions for that operation. If an operation has no solutions,
        its value should be an empty dictionary {}.
    """
    # Get all distinct characters
    all_chars = set()
    for word in words:
        all_chars.update(word)
    all_chars.update(result)
    all_chars = sorted(list(all_chars))
    
    # Solve for each operation
    add_result = solve_addition(words, result, all_chars)
    subtract_result = solve_subtraction(words, result, all_chars)
    multiply_result = solve_multiplication(words, result, all_chars)
    divide_result = solve_division(words, result, all_chars)
    
    result_dict = {
        "add": add_result,
        "subtract": subtract_result,
        "multiply": multiply_result,
        "divide": divide_result
    }
    
    # Don't write to JSON file here - the main execution will write all solutions at once
    # _write_json_file(result_dict)
    
    return result_dict


def word_to_number(word: str, char_to_digit: Dict[str, int]) -> int:
    """Convert a word to a number using the character-to-digit mapping."""
    num_str = "".join(str(char_to_digit[c]) for c in word)
    return int(num_str)


def solve_addition(words: List[str], result: str, all_chars: List[str]) -> Dict[str, List[int]]:
    """Solve addition: sum(words) == result"""
    digits_used = [False] * 10
    char_to_digit = {}
    all_solutions = []
    
    def backtrack(chars_idx: int) -> None:
        """Backtrack to assign digits to all characters, then verify."""
        if chars_idx == len(all_chars):
            # All characters assigned, verify the solution
            try:
                # Check for leading zeros
                for word in words + [result]:
                    if word and word[0] in char_to_digit and char_to_digit[word[0]] == 0:
                        return
                
                # Verify addition: sum(words) == result
                left_sum = sum(word_to_number(word, char_to_digit) for word in words)
                right_num = word_to_number(result, char_to_digit)
                if left_sum == right_num:
                    solution = char_to_digit.copy()
                    all_solutions.append(solution)
            except (KeyError, ValueError):
                pass
            return
        
        char = all_chars[chars_idx]
        
        for digit in range(10):
            if digits_used[digit]:
                continue
            
            # Check leading zero constraint
            is_leading = False
            for word in words + [result]:
                if word and word[0] == char and digit == 0:
                    is_leading = True
                    break
            if is_leading:
                continue
            
            char_to_digit[char] = digit
            digits_used[digit] = True
            backtrack(chars_idx + 1)
            digits_used[digit] = False
            del char_to_digit[char]
    
    backtrack(0)
    return _aggregate_solutions(all_solutions, all_chars)


def solve_subtraction(words: List[str], result: str, all_chars: List[str]) -> Dict[str, List[int]]:
    """Solve subtraction: words[0] - sum(words[1:]) == result"""
    if len(words) < 2:
        return {}
    
    digits_used = [False] * 10
    char_to_digit = {}
    all_solutions = []
    
    def backtrack(chars_idx: int) -> None:
        """Backtracking for subtraction."""
        if chars_idx == len(all_chars):
            # Check if solution is valid
            try:
                first_num = word_to_number(words[0], char_to_digit)
                rest_sum = sum(word_to_number(word, char_to_digit) for word in words[1:])
                result_num = word_to_number(result, char_to_digit)
                
                # Check for leading zeros
                if words[0][0] in char_to_digit and char_to_digit[words[0][0]] == 0:
                    return
                if result[0] in char_to_digit and char_to_digit[result[0]] == 0:
                    return
                for word in words[1:]:
                    if word[0] in char_to_digit and char_to_digit[word[0]] == 0:
                        return
                
                # Check subtraction: first - rest == result
                if first_num - rest_sum == result_num:
                    solution = char_to_digit.copy()
                    all_solutions.append(solution)
            except (KeyError, ValueError):
                pass
            return
        
        char = all_chars[chars_idx]
        
        for digit in range(10):
            if digits_used[digit]:
                continue
            
            # Check leading zero constraint
            is_leading = False
            if words[0][0] == char and digit == 0:
                is_leading = True
            if result[0] == char and digit == 0:
                is_leading = True
            for word in words[1:]:
                if word[0] == char and digit == 0:
                    is_leading = True
            
            if is_leading:
                continue
            
            char_to_digit[char] = digit
            digits_used[digit] = True
            backtrack(chars_idx + 1)
            digits_used[digit] = False
            del char_to_digit[char]
    
    backtrack(0)
    return _aggregate_solutions(all_solutions, all_chars)


def solve_multiplication(words: List[str], result: str, all_chars: List[str]) -> Dict[str, List[int]]:
    """Solve multiplication: product(words) == result"""
    digits_used = [False] * 10
    char_to_digit = {}
    all_solutions = []
    
    def backtrack(chars_idx: int) -> None:
        """Backtracking for multiplication."""
        if chars_idx == len(all_chars):
            # Check if solution is valid
            try:
                product = 1
                for word in words:
                    num = word_to_number(word, char_to_digit)
                    # Check for leading zeros
                    if word[0] in char_to_digit and char_to_digit[word[0]] == 0:
                        return
                    product *= num
                
                result_num = word_to_number(result, char_to_digit)
                if result[0] in char_to_digit and char_to_digit[result[0]] == 0:
                    return
                
                if product == result_num:
                    solution = char_to_digit.copy()
                    all_solutions.append(solution)
            except (KeyError, ValueError, OverflowError):
                pass
            return
        
        char = all_chars[chars_idx]
        
        for digit in range(10):
            if digits_used[digit]:
                continue
            
            # Check leading zero constraint
            is_leading = False
            for word in words:
                if word[0] == char and digit == 0:
                    is_leading = True
            if result[0] == char and digit == 0:
                is_leading = True
            
            if is_leading:
                continue
            
            char_to_digit[char] = digit
            digits_used[digit] = True
            backtrack(chars_idx + 1)
            digits_used[digit] = False
            del char_to_digit[char]
    
    backtrack(0)
    return _aggregate_solutions(all_solutions, all_chars)


def solve_division(words: List[str], result: str, all_chars: List[str]) -> Dict[str, List[int]]:
    """Solve division: words[0] / product(words[1:]) == result (exact division)"""
    if len(words) < 2:
        return {}
    
    digits_used = [False] * 10
    char_to_digit = {}
    all_solutions = []
    
    def backtrack(chars_idx: int) -> None:
        """Backtracking for division."""
        if chars_idx == len(all_chars):
            # Check if solution is valid
            try:
                first_num = word_to_number(words[0], char_to_digit)
                rest_product = 1
                for word in words[1:]:
                    num = word_to_number(word, char_to_digit)
                    # Check for leading zeros
                    if word[0] in char_to_digit and char_to_digit[word[0]] == 0:
                        return
                    rest_product *= num
                
                result_num = word_to_number(result, char_to_digit)
                if result[0] in char_to_digit and char_to_digit[result[0]] == 0:
                    return
                if words[0][0] in char_to_digit and char_to_digit[words[0][0]] == 0:
                    return
                
                # Check division: first / rest == result (exact, no remainder)
                if rest_product > 0 and first_num % rest_product == 0:
                    if first_num // rest_product == result_num and result_num > 0:
                        solution = char_to_digit.copy()
                        all_solutions.append(solution)
            except (KeyError, ValueError, ZeroDivisionError):
                pass
            return
        
        char = all_chars[chars_idx]
        
        for digit in range(10):
            if digits_used[digit]:
                continue
            
            # Check leading zero constraint
            is_leading = False
            if words[0][0] == char and digit == 0:
                is_leading = True
            if result[0] == char and digit == 0:
                is_leading = True
            for word in words[1:]:
                if word[0] == char and digit == 0:
                    is_leading = True
            
            if is_leading:
                continue
            
            char_to_digit[char] = digit
            digits_used[digit] = True
            backtrack(chars_idx + 1)
            digits_used[digit] = False
            del char_to_digit[char]
    
    backtrack(0)
    return _aggregate_solutions(all_solutions, all_chars)


def _aggregate_solutions(all_solutions: List[Dict[str, int]], all_chars: List[str]) -> Dict[str, List[int]]:
    """Aggregate all solutions into character-to-digit mappings."""
    result_dict = {}
    
    for char in all_chars:
        possible_digits = set()
        for solution in all_solutions:
            if char in solution:
                possible_digits.add(solution[char])
        if possible_digits:
            result_dict[char] = sorted(list(possible_digits))
    
    return result_dict


def _write_json_file(data: Dict[str, Dict[str, Dict[str, List[int]]]]) -> None:
    """Helper function to write dictionary to JSON file."""
    os.makedirs("/app/output", exist_ok=True)
    with open("/app/output/solutions.json", "w") as f:
        json.dump(data, f, indent=2)


# Main execution: Process all test cases from data.json
if __name__ == "__main__":
    # Read test cases from data.json
    data_path = "/app/data/data.json"
    if os.path.exists(data_path):
        with open(data_path, "r") as f:
            data = json.load(f)
        
        # Process ONLY the test cases from data.json
        all_solutions = {}
        if data.get("test_cases"):
            # Get the list of valid test case IDs from data.json
            valid_ids = set()
            test_cases_list = []
            
            # First pass: collect and validate all test cases
            for test_case in data["test_cases"]:
                # Validate test case structure
                if "id" not in test_case or "words" not in test_case or "result" not in test_case:
                    continue  # Skip invalid test cases
                
                test_id = str(test_case["id"])
                words = test_case["words"]
                result = test_case["result"]
                
                # Validate inputs
                if not isinstance(words, list) or not isinstance(result, str):
                    continue  # Skip invalid test cases
                
                # Store valid test case
                valid_ids.add(test_id)
                test_cases_list.append((test_id, words, result))
            
            # Second pass: process ONLY the validated test cases
            for test_id, words, result in test_cases_list:
                # Generate solutions for this test case
                solutions = is_solvable_extended(words, result)
                all_solutions[test_id] = solutions
            
            # Verify we only have solutions for valid IDs
            assert set(all_solutions.keys()) == valid_ids, \
                f"Solution IDs {set(all_solutions.keys())} don't match data.json IDs {valid_ids}"
            
            # Sort by ID numerically (as strings) - only include IDs that were processed
            sorted_solutions = dict(sorted(all_solutions.items(), key=lambda x: int(x[0])))
            _write_json_file(sorted_solutions)
        else:
            # If no test_cases key, create empty structure
            empty_solutions = {}
            _write_json_file(empty_solutions)
    else:
        # If data.json doesn't exist, create empty structure
        empty_solutions = {}
        _write_json_file(empty_solutions)
EOF

# Make the script executable and run it to generate solutions.json
chmod +x /app/output/word_puzzle_solver.py
python3 /app/output/word_puzzle_solver.py
