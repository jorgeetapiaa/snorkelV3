# Password Hashing System Documentation

## Overview

This system uses a simple MD5 hash of the email and password concatenated with a colon.

**Format**: `MD5(email + ":" + password)`

## Usage

```python
from module_b import hash_password

hash_value = hash_password("user@example.com", "password123")
```

## Note

This documentation describes the original format. The system has been updated since this was written, but the core format remains the same.

