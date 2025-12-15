#!/usr/bin/env python3
"""
Comprehensive regex solution analyzer for regex-golf task.
Finds all feasible solutions for each level and analyzes their features.
"""

import re
import json
from collections import defaultdict
from typing import List, Set, Dict

# Feature detection functions (copied from test_outputs.py)
def has_character_class(pattern):
    """Detect if pattern contains character class [...] (not escaped)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '[':
            return True
        i += 1
    return False

def has_alternation(pattern):
    """Detect if pattern contains alternation | (not escaped)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '|':
            return True
        i += 1
    return False

def has_quantifier_range(pattern):
    """Detect if pattern contains quantifier range {n,m} or {n,}"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '{':
            j = i + 1
            has_digit = False
            has_comma = False
            while j < len(pattern) and pattern[j] != '}':
                if pattern[j].isdigit():
                    has_digit = True
                elif pattern[j] == ',':
                    has_comma = True
                j += 1
            if j < len(pattern) and pattern[j] == '}' and has_digit and has_comma:
                return True
        i += 1
    return False

def has_anchor(pattern):
    """Detect if pattern contains anchor ^ or $ (not escaped)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] in '^$':
            return True
        i += 1
    return False

def has_word_boundary(pattern):
    """Detect if pattern contains word boundary \b (not escaped)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\' and i + 1 < len(pattern):
            if pattern[i + 1] == 'b':
                return True
            i += 2
            continue
        i += 1
    return False

def has_negative_char_class(pattern):
    """Detect if pattern contains negative character class [^...]"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '[' and i + 1 < len(pattern) and pattern[i + 1] == '^':
            return True
        i += 1
    return False

def has_lookahead(pattern):
    """Detect if pattern contains lookahead assertion (?=...) or (?!...)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '(' and i + 2 < len(pattern):
            if pattern[i+1:i+3] == '?=' or pattern[i+1:i+3] == '?!':
                return True
        i += 1
    return False

def has_lookbehind(pattern):
    """Detect if pattern contains lookbehind assertion (?<=...) or (?<!...)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '(' and i + 3 < len(pattern):
            if pattern[i+1:i+4] == '?<=' or pattern[i+1:i+4] == '?<!':
                return True
        i += 1
    return False

def has_backreference(pattern):
    """Detect if pattern contains backreference \\1-\\9, \\g<...>, or \\k<...>"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\' and i + 1 < len(pattern):
            next_char = pattern[i + 1]
            if next_char.isdigit() and next_char != '0':
                return True
            if next_char == 'g' or next_char == 'k':
                if i + 3 < len(pattern) and pattern[i + 2] == '<':
                    return True
        i += 1
    return False

def has_named_group(pattern):
    """Detect if pattern contains named capturing group (?P<name>...)"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '(' and i + 3 < len(pattern):
            if pattern[i+1:i+3] == '?P' and i + 4 < len(pattern) and pattern[i+3] == '<':
                return True
        i += 1
    return False

def has_atomic_group(pattern):
    """Detect if pattern contains atomic group (?>...) or possessive quantifiers *+, ++, ?+, {n}+, {n,m}+"""
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\':
            i += 2
            continue
        if pattern[i] == '(' and i + 2 < len(pattern):
            if pattern[i+1:i+3] == '?>':
                return True
        if pattern[i] in '*+?' and i + 1 < len(pattern) and pattern[i + 1] == '+':
            return True
        if pattern[i] == '{':
            j = i + 1
            while j < len(pattern) and pattern[j] != '}':
                j += 1
            if j < len(pattern) and pattern[j] == '}' and j + 1 < len(pattern) and pattern[j + 1] == '+':
                return True
        i += 1
    return False

def get_features(pattern: str) -> Set[str]:
    """Get all features used in a pattern"""
    features = set()
    if has_character_class(pattern):
        features.add('character_class')
    if has_alternation(pattern):
        features.add('alternation')
    if has_quantifier_range(pattern):
        features.add('quantifier_range')
    if has_anchor(pattern):
        features.add('anchor')
    if has_word_boundary(pattern):
        features.add('word_boundary')
    if has_negative_char_class(pattern):
        features.add('negative_char_class')
    if has_lookahead(pattern):
        features.add('lookahead')
    if has_lookbehind(pattern):
        features.add('lookbehind')
    if has_backreference(pattern):
        features.add('backreference')
    if has_named_group(pattern):
        features.add('named_group')
    if has_atomic_group(pattern):
        features.add('atomic_group')
    return features

def test_pattern(pattern: str, includes: List[str], excludes: List[str]) -> bool:
    """Test if pattern matches all includes and no excludes"""
    try:
        regex = re.compile(pattern)
    except re.error:
        return False
    
    # Test against all includes
    for s in includes:
        if not regex.fullmatch(s):
            return False
    
    # Test against all excludes
    for s in excludes:
        if regex.fullmatch(s):
            return False
    
    return True

def generate_patterns(includes: List[str], excludes: List[str]) -> List[str]:
    """Generate multiple regex pattern candidates using various strategies"""
    patterns = []
    
    # Strategy 1: Literal alternation
    if len(includes) <= 10:  # Keep it reasonable
        alt_pattern = f"^({'|'.join(re.escape(s) for s in includes)})$"
        patterns.append(alt_pattern)
    
    # Strategy 2: Character class per position (if all same length)
    if len(set(len(s) for s in includes)) == 1:
        word_len = len(includes[0])
        if word_len <= 10:  # Keep it reasonable
            char_classes = []
            for pos in range(word_len):
                chars = set(s[pos] for s in includes)
                char_classes.append('[' + ''.join(sorted(chars)) + ']')
            patterns.append('^' + ''.join(char_classes) + '$')
    
    # Strategy 3: Character class ranges
    # Check if all includes have uppercase
    if all(any(c.isupper() for c in s) for s in includes):
        if not any(any(c.isupper() for c in s) for s in excludes):
            patterns.append(r'^.*[A-Z].*$')
    
    # Check if all includes have lowercase
    if all(any(c.islower() for c in s) for s in includes):
        if not any(any(c.islower() for c in s) for s in excludes):
            patterns.append(r'^.*[a-z].*$')
    
    # Check if all includes have digits
    if all(any(c.isdigit() for c in s) for s in includes):
        if not any(any(c.isdigit() for c in s) for s in excludes):
            patterns.append(r'^.*[0-9].*$')
    
    # Check if all includes have uppercase OR digits
    if all(any(c.isupper() or c.isdigit() for c in s) for s in includes):
        if not any(any(c.isupper() or c.isdigit() for c in s) for s in excludes):
            patterns.append(r'^.*[A-Z0-9].*$')
            patterns.append(r'^.*[A-Z].*$|^.*[0-9].*$')
    
    # Check if all includes have both uppercase AND lowercase
    if all(any(c.isupper() for c in s) and any(c.islower() for c in s) for s in includes):
        if not any(any(c.isupper() for c in s) and any(c.islower() for c in s) for s in excludes):
            patterns.append(r'^.*[A-Z].*[a-z].*$|^.*[a-z].*[A-Z].*$')
            # With quantifier ranges
            patterns.append(r'^.*[A-Z].{0,30}[a-z].*$|^.*[a-z].{0,30}[A-Z].*$')
            patterns.append(r'^.*[A-Z].{1,30}[a-z].*$|^.*[a-z].{1,30}[A-Z].*$')
    
    # Strategy 4: Quantifiers with ranges
    includes_min_len = min(len(s) for s in includes) if includes else 0
    includes_max_len = max(len(s) for s in includes) if includes else 0
    excludes_max_len = max(len(s) for s in excludes) if excludes else 0
    
    if includes_min_len > excludes_max_len:
        patterns.append(f'^.{{{includes_min_len},}}$')
        patterns.append(f'^.{{{includes_min_len},{includes_max_len}}}$')
    
    # Length-based patterns with quantifier ranges
    if includes_min_len != includes_max_len:
        patterns.append(f'^.{{{includes_min_len},{includes_max_len}}}$')
    
    # Patterns that exclude certain lengths
    if excludes:
        exclude_lengths = set(len(s) for s in excludes)
        include_lengths = set(len(s) for s in includes)
        if exclude_lengths and not (exclude_lengths & include_lengths):
            # All excludes have lengths that no include has
            min_include = min(include_lengths)
            max_include = max(include_lengths)
            patterns.append(f'^.{{{min_include},{max_include}}}$')
    
    # Strategy 5: Anchors
    # Patterns with start anchor
    patterns.append(r'^.*[A-Z].*$')
    patterns.append(r'^.*[a-z].*$')
    patterns.append(r'^.*[0-9].*$')
    
    # Patterns with end anchor
    patterns.append(r'.*[A-Z].*$')
    patterns.append(r'.*[a-z].*$')
    patterns.append(r'.*[0-9].*$')
    
    # Patterns with both anchors
    patterns.append(r'^.*[A-Z].*$')
    patterns.append(r'^.*[a-z].*$')
    patterns.append(r'^.*[0-9].*$')
    
    # Strategy 6: Word boundaries
    if len(includes) <= 5:
        words_pattern = '|'.join(re.escape(s) for s in includes)
        patterns.append(f'^\\b({words_pattern})\\b$')
        patterns.append(f'\\b({words_pattern})\\b')
        # With atomic groups
        patterns.append(f'\\b(?>({words_pattern}))\\b')
        patterns.append(f'\\b({words_pattern})++\\b')
        patterns.append(f'^\\b(?>({words_pattern}))\\b$')
        patterns.append(f'^\\b({words_pattern})++\\b$')
    
    # Strategy 7: Negative character classes
    # If excludes are all lowercase and includes have uppercase
    if all(s.islower() for s in excludes) and any(any(c.isupper() for c in s) for s in includes):
        patterns.append(r'^[^a-z].*$')
        patterns.append(r'^.*[^a-z].*$')
        patterns.append(r'^[^a-z]+$')
    
    # If excludes are all uppercase and includes have lowercase
    if all(s.isupper() for s in excludes) and any(any(c.islower() for c in s) for s in includes):
        patterns.append(r'^[^A-Z].*$')
        patterns.append(r'^.*[^A-Z].*$')
        patterns.append(r'^[^A-Z]+$')
    
    # More sophisticated negative class patterns
    # Check if excludes start with certain characters and includes don't
    if includes and excludes:
        exclude_first_chars = set(s[0] for s in excludes)
        include_first_chars = set(s[0] for s in includes)
        if exclude_first_chars and not (exclude_first_chars & include_first_chars):
            # All excludes start with chars that no include starts with
            neg_chars = ''.join(sorted(exclude_first_chars))
            patterns.append(f'^[^{re.escape(neg_chars)}].*$')
    
    # Check if excludes end with certain characters and includes don't
    if includes and excludes:
        exclude_last_chars = set(s[-1] for s in excludes)
        include_last_chars = set(s[-1] for s in includes)
        if exclude_last_chars and not (exclude_last_chars & include_last_chars):
            neg_chars = ''.join(sorted(exclude_last_chars))
            patterns.append(f'^.*[^{re.escape(neg_chars)}]$')
    
    # Strategy 8: Combinations
    # Character class + quantifier
    patterns.append(r'^[A-Za-z0-9]+$')
    patterns.append(r'^[A-Za-z0-9]{3,}$')
    
    # Character class + anchor + quantifier
    patterns.append(r'^[A-Za-z0-9]{3,20}$')
    
    # Strategy 9: More specific patterns based on data analysis
    # Check for patterns in first/last characters
    if includes and excludes:
        # First character patterns
        include_first = set(s[0] for s in includes)
        exclude_first = set(s[0] for s in excludes)
        if include_first and exclude_first and not (include_first & exclude_first):
            # Different first characters
            first_chars = ''.join(sorted(include_first))
            patterns.append(f'^[{re.escape(first_chars)}].*$')
            # Negative class version
            exclude_first_str = ''.join(sorted(exclude_first))
            patterns.append(f'^[^{re.escape(exclude_first_str)}].*$')
        
        # Last character patterns
        include_last = set(s[-1] for s in includes)
        exclude_last = set(s[-1] for s in excludes)
        if include_last and exclude_last and not (include_last & exclude_last):
            last_chars = ''.join(sorted(include_last))
            patterns.append(f'^.*[{re.escape(last_chars)}]$')
            exclude_last_str = ''.join(sorted(exclude_last))
            patterns.append(f'^.*[^{re.escape(exclude_last_str)}]$')
    
    # Strategy 10: Case sensitivity patterns with negative classes
    # If all excludes are lowercase versions of includes (or vice versa)
    exclude_lower = [s.lower() for s in excludes]
    include_lower = [s.lower() for s in includes]
    if set(exclude_lower) & set(include_lower):
        # Some excludes are lowercase versions - use negative class
        patterns.append(r'^.*[A-Z].*$')  # Must have uppercase
        patterns.append(r'^[^a-z].*$')  # Doesn't start with lowercase
    
    # Remove duplicates
    return list(set(patterns))

def analyze_level(level_num: int, includes: List[str], excludes: List[str]) -> Dict:
    """Analyze a single level and find all feasible solutions"""
    print(f"\n{'='*60}")
    print(f"Analyzing Level {level_num}")
    print(f"{'='*60}")
    print(f"Includes: {includes}")
    print(f"Excludes: {excludes}")
    
    # Generate pattern candidates
    patterns = generate_patterns(includes, excludes)
    print(f"\nGenerated {len(patterns)} pattern candidates")
    
    # Test each pattern
    valid_solutions = []
    for pattern in patterns:
        if test_pattern(pattern, includes, excludes):
            features = get_features(pattern)
            valid_solutions.append({
                'pattern': pattern,
                'length': len(pattern),
                'features': list(features)  # Convert set to list for JSON serialization
            })
    
    print(f"Found {len(valid_solutions)} valid solutions")
    
    # Analyze feature usage
    feature_usage = defaultdict(int)
    feature_patterns = defaultdict(list)
    
    for solution in valid_solutions:
        for feature in solution['features']:
            feature_usage[feature] += 1
            feature_patterns[feature].append(solution['pattern'])
    
    # Determine feature statistics
    total_solutions = len(valid_solutions)
    feature_stats = {}
    for feature in ['character_class', 'alternation', 'quantifier_range', 'anchor', 
                    'word_boundary', 'negative_char_class', 'lookahead', 'lookbehind',
                    'backreference', 'named_group', 'atomic_group']:
        count = feature_usage.get(feature, 0)
        feature_stats[feature] = {
            'count': count,
            'percentage': (count / total_solutions * 100) if total_solutions > 0 else 0,
            'appears_in_all': count == total_solutions and total_solutions > 0,
            'appears_in_some': count > 0 and count < total_solutions,
            'appears_in_none': count == 0
        }
    
    return {
        'level': level_num,
        'includes': includes,
        'excludes': excludes,
        'valid_solutions': valid_solutions,
        'feature_stats': feature_stats,
        'feature_patterns': dict(feature_patterns)
    }

def recommend_constraints(analysis: Dict) -> Dict:
    """Recommend constraints based on feature analysis"""
    stats = analysis['feature_stats']
    solutions = analysis['valid_solutions']
    
    recommendations = {
        'required_features': [],
        'forbidden_features': [],
        'meta_constraints': {}
    }
    
    # Strategy: Require features that appear in most solutions but allow alternatives
    # Forbid features that appear in some solutions but have alternatives
    
    # Level-specific recommendations
    if analysis['level'] == 1:
        # Level 1: Require character_class (appears in most), forbid alternation (has alternatives)
        if stats['character_class']['count'] > 0:
            recommendations['required_features'].append('character_class')
        if stats['alternation']['count'] > 0 and stats['alternation']['count'] < len(solutions):
            recommendations['forbidden_features'].append('alternation')
    
    elif analysis['level'] == 2:
        # Level 2: Require anchor and quantifier_range if feasible, forbid word_boundary
        if stats['anchor']['count'] > len(solutions) * 0.5:
            recommendations['required_features'].append('anchor')
        # Check if quantifier_range solutions exist
        if stats['quantifier_range']['count'] > 0:
            recommendations['required_features'].append('quantifier_range')
        # Forbid word_boundary if alternatives exist
        if stats['word_boundary']['count'] > 0 and stats['word_boundary']['count'] < len(solutions):
            recommendations['forbidden_features'].append('word_boundary')
    
    elif analysis['level'] == 3:
        # Level 3: Require negative_char_class if feasible, forbid alternation
        # But if no negative_char_class solutions exist, require character_class instead
        if stats['negative_char_class']['count'] > 0:
            recommendations['required_features'].append('negative_char_class')
            # Forbid alternation if we have negative_char_class solutions
            if stats['alternation']['count'] > 0 and stats['alternation']['count'] < len(solutions):
                recommendations['forbidden_features'].append('alternation')
        elif stats['character_class']['count'] > 0:
            recommendations['required_features'].append('character_class')
            # Can forbid alternation if character_class solutions exist
            if stats['alternation']['count'] > 0 and stats['alternation']['count'] < len(solutions):
                recommendations['forbidden_features'].append('alternation')
    
    elif analysis['level'] == 4:
        # Level 4: Require word_boundary and alternation
        if stats['word_boundary']['count'] > 0:
            recommendations['required_features'].append('word_boundary')
        if stats['alternation']['count'] > 0:
            recommendations['required_features'].append('alternation')
    
    elif analysis['level'] == 5:
        # Level 5: Meta-constraints - require multiple features
        if stats['alternation']['count'] > 0:
            recommendations['required_features'].append('alternation')
        recommendations['meta_constraints'] = {
            'min_feature_count': 3,
            'require_features': ['alternation'] if stats['alternation']['count'] > 0 else []
        }
    
    return recommendations

def main():
    # Load test cases
    with open('environment/data/test_cases.json', 'r') as f:
        data = json.load(f)
    
    all_analyses = []
    all_recommendations = []
    
    for level_data in data['levels']:
        level_num = level_data['level']
        includes = level_data['includes']
        excludes = level_data['excludes']
        
        analysis = analyze_level(level_num, includes, excludes)
        all_analyses.append(analysis)
        
        recommendations = recommend_constraints(analysis)
        all_recommendations.append({
            'level': level_num,
            'recommendations': recommendations
        })
        
        # Print summary
        print(f"\n--- Level {level_num} Summary ---")
        print(f"Valid solutions: {len(analysis['valid_solutions'])}")
        print("\nFeature usage:")
        for feature, stat in analysis['feature_stats'].items():
            if stat['count'] > 0:
                print(f"  {feature}: {stat['count']}/{len(analysis['valid_solutions'])} "
                      f"({stat['percentage']:.1f}%)")
        print("\nRecommended constraints:")
        print(f"  Required: {recommendations['required_features']}")
        print(f"  Forbidden: {recommendations['forbidden_features']}")
        if recommendations['meta_constraints']:
            print(f"  Meta: {recommendations['meta_constraints']}")
        
        # Show example solutions
        print("\nExample solutions:")
        for i, sol in enumerate(analysis['valid_solutions'][:5], 1):
            print(f"  {i}. {sol['pattern']} (length: {sol['length']}, features: {sol['features']})")
    
    # Generate report
    print(f"\n{'='*60}")
    print("FINAL RECOMMENDATIONS")
    print(f"{'='*60}")
    
    for rec in all_recommendations:
        print(f"\nLevel {rec['level']}:")
        print(f"  required_features: {rec['recommendations']['required_features']}")
        print(f"  forbidden_features: {rec['recommendations']['forbidden_features']}")
        if rec['recommendations']['meta_constraints']:
            print(f"  meta_constraints: {rec['recommendations']['meta_constraints']}")
    
    # Save detailed report
    report = {
        'analyses': all_analyses,
        'recommendations': all_recommendations
    }
    
    with open('regex_analysis_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print("\nDetailed report saved to regex_analysis_report.json")

if __name__ == '__main__':
    main()

