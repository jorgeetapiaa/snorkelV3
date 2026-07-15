# Correction Type
oracle_failure

# What is your analysis of the TBench task you downloaded above? (optional)
Not fixable: the task is unfixable without modifying instructions or for some other reason

# Why is the task unfixable?
The oracle fix is in. I added shebang detection to the BuildTar function in solve.sh so any regular file starting with pound bang gets its executable bits set on the tar header. That makes bin slash hello.sh come out with mode zero seven five five instead of zero six four four. I also added allow_internet equals false to task.toml since it was missing.

Four hard blockers sit outside my scope.

One and two. The blacklisted database check flags rubrics.txt as using Oracle because it matches the substring oci_ inside strings like oci_pack. This is a false positive from the OCI container image term, not the Oracle database. A rubric author needs to rename the matching tokens.

Three. The Dockerfile FROM golang:1.23.4-bookworm has no digest pin at all.

Four. The Dockerfile uses golang:1.23.4-bookworm. The canonical Go base is golang:1.24-bookworm with the digest 1a6d4452 and onwards under the public.ecr.aws prefix.

A few soft warnings. environment slash lacks a .dockerignore. tests slash test.sh runs curl. The category_classifier check errored with an unrelated 404 from an invalid model name.

A rubric correction owner needs to rename the oci_ substrings in rubrics.txt so the Oracle database blacklist stops matching. An environment correction owner needs to swap the Dockerfile FROM line to the canonical Go 1.24-bookworm at digest 1a6d4452 and onwards under the public.ecr.aws prefix, and add a .dockerignore. A tests correction owner needs to move the curl call out of test.sh into the Dockerfile.