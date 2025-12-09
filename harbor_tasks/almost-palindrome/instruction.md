For a binary string r, we define f(r) as the result of the following process:

Delete all `10` substrings† simultaneously from r;
Repeat the above operation until there are no `10` substrings in r.

For example, f(100110001) = 001 because r changes as follows:
`100110001 -> 01011001 -> 001`.

We call a binary string s almost-palindrome if and only if f(s) = f(rev(s)).

Aquawave has given you an integer n. You have to help him find the number
of distinct almost-palindrome binary strings of length n, modulo 998244353.

*A binary string is a string where each character is either `0` or `1`.*

† A string a is a substring of a string b if a can be obtained from b by
  deletion of several (possibly zero or all) characters from the beginning
  and several (possibly zero or all) characters from the end.

‡ `rev(s)` is the string obtained by writing s from right to left. For
example, `rev(10100) = 00101`.

Input
------
Given `n` (1 ≤ n ≤ 100) (the length of the binary strings).

Success Criteria
----------------
You must create a file `/app/solution.py` containing a function `solve(n: int) -> int:`
that return the number of distinct almost-palindrome binary strings of length `n` modulo 998244353.


Example and step-by-step process
--------------------------------

We illustrate the process `f(r)` and the definition of almost-palindrome with small examples.

1) How `f(r)` works (example):

- Let `r = 1001`.
- Delete all `10` substrings simultaneously: `1001` has `10` at positions 1-2, removing it yields `01`.
- Now `01` contains no `10`, so `f(1001) = 01`.

- Reverse `r`: `rev(r) = 1001` (same in this case). So `f(rev(r)) = 01` and therefore `r` is an almost-palindrome.

2) Small enumeration (n = 2) — count almost-palindromes by checking all strings:

- `00`: `f(00) = 00`, `rev(00) = 00` → almost-palindrome.
- `01`: `f(01) = 01` (no `10`), `rev(01) = 10` and `f(10) = ""` → not almost-palindrome.
- `10`: `f(10) = ""`, `rev(10) = 01` and `f(01) = 01` → not almost-palindrome.
- `11`: `f(11) = 11`, `rev(11) = 11` → almost-palindrome.

So for `n = 2` there are 2 almost-palindrome strings: `00` and `11`.

3) Quick check (n = 1): both `0` and `1` are almost-palindromes because a single character reverses to itself.

These examples should help you understand the deletion process and the equality condition `f(s) = f(rev(s))` that defines almost-palindromes. Your `solve(n)` should compute the count of such distinct length-`n` binary strings modulo `998244353`.
