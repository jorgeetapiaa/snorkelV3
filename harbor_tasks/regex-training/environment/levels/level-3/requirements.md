Match records in this exact format:

`animal:id:zone`

Constraints:
- `animal` is one of: `cat`, `dog`, `fox`, `lynx`
- `id` is either:
  - exactly 3 digits with no leading zero (100-999), or
  - exactly 2 uppercase hexadecimal chars (`0-9`, `A-F`)
- `zone` is one of: `us`, `eu`, `ap`

Your regex must use at least one true capture group (not only non-capturing groups).
