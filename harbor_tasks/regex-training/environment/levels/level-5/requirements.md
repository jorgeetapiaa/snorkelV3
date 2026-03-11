Match strings with this tokenization rule:

- Build one or more chunks from `ab` or `a`.
- Chunk parsing is left-to-right with `ab` preferred over `a` whenever both can match.
- After the chunk sequence, the string must end with the literal suffix `b!`.

Your regex must use atomic grouping `(?>...)`.
Do not use lookarounds or backreferences in this level.
