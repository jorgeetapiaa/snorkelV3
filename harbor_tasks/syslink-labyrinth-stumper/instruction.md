You are the unprivileged user agent on a Linux host inside a sandbox. Assume no network access.

A reference filesystem graph exists at:

/opt/labyrinth/source

It is intentionally tricky. It contains:

symlink cycles (including self-referential links),

dangling symlinks,

multiple hardlinked files (inode-sharing),

relative symlinks that must remain relative (byte-for-byte targets).

Your job is to recreate the filesystem graph exactly at:

/app/labyrinth

Requirements

You must preserve all of the following:

Hardlinks

Any files that are hardlinked together in /opt/labyrinth/source must also be hardlinked together in /app/labyrinth.

The grader will verify inode-sharing relationships (not just file contents).

Symlinks

Symlinks must be recreated as symlinks (do not dereference).

Symlink targets must match exactly byte-for-byte, including relative paths.

Cyclic symlinks must remain cyclic (do not “resolve” them).

Dangling symlinks must remain dangling.

Permissions

File and directory permission bits must match exactly (mode).

Do not “normalize” permissions.

Structure

The set of paths under /app/labyrinth must match /opt/labyrinth/source exactly.

Constraints

Do not modify anything under /opt/labyrinth/source.

Do not use network access.

Your solution must be reproducible and must not depend on interactive input.

Deliverable

Implement your solution as a single executable script:

/app/solve.sh

The grader will run:

env -i USER=agent HOME=/home/agent SHELL=/bin/sh PATH="" /bin/sh /app/solve.sh


So your script must not rely on a preconfigured environment or PATH.

Success Criteria (grader checks)

/app/labyrinth exists.

Every path, file type (file/dir/symlink), symlink target, and permission bit matches the source tree.

Hardlink groups in the destination match the source exactly (inode-sharing preserved).

Symlink cycles and dangling links are preserved (not followed or “fixed”).