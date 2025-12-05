# Password Policy Documentation

## Overview
This document describes the password requirements and common patterns used in the legacy authentication system. Note that some sections may contain outdated information or contradictory statements that need to be reconciled.

## Password Requirements

### Length
- Minimum length: 6 characters (though some older accounts may have shorter passwords)
- Maximum length: 12 characters (but exceptions exist for admin accounts)
- Most common lengths: 8-10 characters
- **IMPORTANT**: The minimum was changed from 4 to 6 in 2019, so older accounts might not follow this rule

### Character Requirements
- Must contain at least one lowercase letter (usually)
- Must contain at least one uppercase letter (optional but common, except for admin accounts which often require it)
- Must contain at least one digit (most of the time)
- Special characters are optional (though some users prefer them)
- **CONTRADICTION**: Some documentation says uppercase is required, but analysis shows only ~60% of passwords have uppercase

## Common Password Patterns

### Pattern 1: User Information Based
Passwords often include user's personal information, though not always:
- Birth year (full 4-digit year or last 2 digits) - very common
- Favorite color (lowercase, capitalized, or uppercase) - users often use this
- Favorite animal (lowercase, capitalized, or uppercase) - sometimes used
- **IMPLICIT**: Users with older accounts (created before 2020) tend to use simpler patterns
- **IMPLICIT**: Newer passwords (created after 2020) often include more combinations

Examples:
- If user has birth_year=1990 and favorite_color="blue": passwords like "blue1990", "Blue1990", "BLUE1990", "blue90" are common
- Combinations: "bluecat1990", "Blue1990", "BLUE90"
- **NOTE**: Some users reverse the order: "1990blue" instead of "blue1990"

### Pattern 2: Common Base Words
Common base words that users often use (but not always):
- "password", "admin", "user", "test", "welcome", "hello", "secret"
- **IMPLICIT**: Admin accounts rarely use "password" as a base word
- **IMPLICIT**: Test accounts often use "test" or "user" as base words

These are often combined with:
- Digits (especially years or simple sequences like "123", "2024")
- User's favorite color or animal
- **IMPLICIT**: Favorite numbers from user preferences are sometimes used instead of birth years

### Pattern 3: Simple Transformations
Common transformations applied to base words (when applicable):
- Capitalize first letter: "password" → "Password"
- Append digits: "admin" → "admin123", "admin2024"
- Append year: "user" → "user1990", "user90"
- Combine with color: "test" → "testblue", "TestBlue"
- **IMPLICIT**: Pet names from user preferences are sometimes used instead of animals

### Pattern 4: Sequential Patterns
Simple sequential patterns (less common but still seen):
- "abc123", "123456", "qwerty123"
- Years: "2020", "2021", "2022", "2023", "2024"
- **IMPLICIT**: Account age (in days) sometimes influences password patterns

### Pattern 5: Puzzle-Based Passwords
Some accounts require computational puzzles:
- Password may be derived from a hash of user data (birth_year + favorite_color + "puzzle")
- **IMPLICIT**: Accounts with requires_puzzle flag need special handling
- **IMPLICIT**: Puzzle passwords are typically 8 characters, derived from MD5 hash of computed input

## Password Generation Strategy

When generating password candidates:
1. Start with user's personal information (birth_year, favorite_color, favorite_animal) - but also check user_preferences.json and user_history.json
2. Apply common transformations (capitalization, digit appending)
3. Include common base words with user-specific modifications
4. Generate variations with different combinations
5. **IMPLICIT**: For puzzle accounts, compute password from hash of (birth_year + favorite_color + "puzzle")
6. **IMPLICIT**: Cross-reference multiple data sources (profiles, preferences, history) to find patterns

## Context-Dependent Rules

### Admin Accounts
- Admin accounts often use "Admin" or "admin" as base word
- They may include underscores or special formatting
- **EXCEPTION**: Admin format uses underscore separator in hash, not colon or pipe

### Legacy Accounts
- Legacy domain accounts (@legacy.com) use old format regardless of other flags
- These accounts may have simpler passwords
- **IMPLICIT**: Legacy accounts created before 2020 are even simpler

### Short Passwords
- Passwords shorter than 8 characters use old format (email not lowercased)
- **IMPLICIT**: These are often simpler passwords like "short7" or "tiny6"

## Temporal Rules

- **IMPLICIT**: Newer passwords (created after 2020) tend to be longer and more complex
- **IMPLICIT**: Older passwords (created before 2020) are often simpler
- **IMPLICIT**: Account age (from user_history.json) may influence password patterns
- **IMPLICIT**: Last login year might correlate with password complexity

## Negative Examples (What to Avoid)

- Passwords that are too simple (like "123456") are rare in this dataset
- Passwords with only letters (no digits) are uncommon
- Passwords with only digits (no letters) are very rare

## Notes and Contradictions

- Users tend to use memorable information (birth years, favorite things) - but not always
- Simple passwords are more common than complex ones - though complexity varies by account type
- Year-based passwords are very common (especially birth years) - but also check last_login_year
- Color and animal names are frequently used as password components - but also check pet names from preferences
- **CONTRADICTION**: Some documentation says minimum length is 4, others say 6 - the actual minimum appears to be 6 for most accounts
- **CONTRADICTION**: Uppercase requirement is stated but not consistently enforced
- **IMPLICIT**: The system has evolved over time, so patterns may vary based on when accounts were created

## Important Reminders

- Always cross-reference user_profiles.json, user_preferences.json, and user_history.json
- Check database columns for additional metadata (email_domain, user_category, password_length, requires_puzzle)
- Some accounts require puzzle-solving rather than dictionary attacks
- Format variants depend on multiple conditions (domain, category, password length, flags) - check priority order
- Fake accounts may have valid-looking hashes but don't match any format - validate carefully
