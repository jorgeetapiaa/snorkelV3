# Strategy Shape

A strategy may include opening guesses, numeric weights for the built-in partition scorer, and a hard mode flag.

The built-in scorer evaluates possible guesses against the remaining candidate answers. It prefers guesses that reduce expected remaining candidates, avoid large feedback buckets, and keep useful candidate words available.
