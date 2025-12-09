You are given a permutation a1, a2, …, an of the integers 1..n.

A subarray [l, r] (1-based, inclusive) is called "copium" if its
elements can be rearranged to form a sequence of consecutive integers.
Equivalently:

	max(a_l, ..., a_r) - min(a_l, ..., a_r) = r - l

For each k in 0..n compute the maximum possible number of copium
subarrays after freely rearranging the last n-k elements of the array
(that is, you may permute positions k+1..n arbitrarily).

Input
  - Given n (1 ≤ n ≤ 2⋅10^5) integers a1, a2, …, an (a permutation of 1..n).

Success Criteria 
  - Create a file `/app/solution.py` containing a function exactly 
  named `solve(p : list[int])--> list[int]` that return a list of 
  n+1 integers the i-th(0...n) value should be the maximum number of copium
  subarrays achievable when rearranging the last n-i elements (i corresponds to k).
  In other words, output answers for k = 0, 1, ..., n in a list.


Example (step-by-step)

Input permutation: `p = [3, 1, 4, 2]` (n = 4).

Definition reminder: a subarray `[l,r]` is copium iff `max(p[l..r]) - min(p[l..r]) = r - l`.

We compute the maximum number of copium subarrays achievable for each `k = 0..4` when we may permute positions `k+1..n` freely.

- k = 4 (no rearrangement): array fixed `3 1 4 2`. Singletons (4) + the whole array `[1,4]` is copium → total = **5**.

- k = 3 (permute positions 4..4 only): no change possible → **5**.

- k = 2 (permute positions 3..4): best rearrangement is `3 1 2 4`, which yields **7** copium subarrays.

- k = 1 (permute positions 2..4): best rearrangement (e.g. `3 2 1 4`) yields **8** copium subarrays.

- k = 0 (permute whole array): choose `1 2 3 4`, every subarray is copium → `n(n+1)/2 = 10`.

Final answers for `k = 0..4`: `[10, 8, 7, 5, 5]`.


