#!/usr/bin/env python3

import os
import shutil
import pwd
import grp
import subprocess
import sys

# Helper functions for user and group setup.
# These are written to be safe to run more than once (idempotent).


def ensure_group_exists(name):
    """Make sure a Unix group with the given name exists. Create it if missing."""
    try:
        grp.getgrnam(name)
        return
    except KeyError:
        pass

    result = subprocess.run(["groupadd", name], check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create group '{name}', exit code {result.returncode}")


def create_or_fix_user(username, primary_group, want_home, desired_shell, comment=None):
    """Ensure a user exists with the desired group, shell, and home behavior."""
    ensure_group_exists(primary_group)

    try:
        user = pwd.getpwnam(username)
        user_exists = True
    except KeyError:
        user_exists = False
        user = None

    if not user_exists:
        _create_user(username, primary_group, want_home, desired_shell, comment)
    else:
        _fix_existing_user(user, username, primary_group, want_home, desired_shell, comment)


def _create_user(username, primary_group, want_home, desired_shell, comment=None):
    """Create a new user with the given settings."""
    if want_home == "yes":
        cmd = ["useradd", "-m", "-g", primary_group, "-s", desired_shell]
    else:
        cmd = [
            "useradd",
            "-M",
            "-g",
            primary_group,
            "-s",
            desired_shell,
            "-d",
            "/nonexistent",
        ]
    
    if comment is not None:
        cmd.extend(["-c", comment])
    
    cmd.append(username)

    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create user '{username}', exit code {result.returncode}")


def _fix_existing_user(user_entry, username, primary_group, want_home, desired_shell, comment=None):
    """Update an existing user so it matches the desired configuration."""
    current_gid = user_entry.pw_gid
    current_home = user_entry.pw_dir
    current_shell = user_entry.pw_shell
    current_gecos = user_entry.pw_gecos

    desired_gid = grp.getgrnam(primary_group).gr_gid

    if current_gid != desired_gid:
        result = subprocess.run(["usermod", "-g", primary_group, username], check=False)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to change primary group for '{username}'")

    if current_shell != desired_shell:
        result = subprocess.run(["usermod", "-s", desired_shell, username], check=False)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to change shell for '{username}'")

    if comment is not None and current_gecos != comment:
        result = subprocess.run(["usermod", "-c", comment, username], check=False)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to change comment/GECOS for '{username}'")

    if want_home == "yes":
        if not os.path.isdir(current_home):
            os.makedirs(current_home, exist_ok=True)
            result = subprocess.run(
                ["chown", f"{username}:{primary_group}", current_home],
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(f"Failed to chown home for '{username}'")
    else:
        if current_home != "/nonexistent":
            if os.path.isdir(current_home):
                subprocess.run(["rm", "-rf", current_home], check=False)
            result = subprocess.run(
                ["usermod", "-d", "/nonexistent", username],
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(f"Failed to repoint home for '{username}' to /nonexistent")


def install_custom_skel():
    """Copy skeleton files into /etc/skel so new users inherit the banner."""
    src = "/app/task-skel"
    dest = "/etc/skel"

    if not os.path.isdir(src):
        return

    os.makedirs(dest, exist_ok=True)
    _copy_tree(src, dest)
    _normalize_permissions(dest)


def copy_skel_to_existing_homes():
    """Copy skeleton files from /etc/skel to existing user home directories."""
    skel_dir = "/etc/skel"
    
    if not os.path.isdir(skel_dir):
        return
    
    users_with_homes = ["alice", "bob", "wheeluser"]
    
    for username in users_with_homes:
        try:
            user = pwd.getpwnam(username)
            home_dir = user.pw_dir
            
            if os.path.isdir(home_dir) and home_dir != "/nonexistent":
                _copy_tree(skel_dir, home_dir)
                subprocess.run(["chown", "-R", f"{username}:{user.pw_gid}", home_dir], check=False)
        except KeyError:
            continue


def _copy_tree(src, dest):
    """Copy the contents of src into dest, keeping directories in place."""
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        if rel == ".":
            target_dir = dest
        else:
            target_dir = os.path.join(dest, rel)

        os.makedirs(target_dir, exist_ok=True)

        for name in files:
            src_path = os.path.join(root, name)
            dest_path = os.path.join(target_dir, name)
            shutil.copy2(src_path, dest_path)


def _normalize_permissions(dest):
    """Set directory and file permissions to safe defaults (dirs: 755, files: 644)."""
    for root, dirs, files in os.walk(dest):
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o755)
        for f in files:
            os.chmod(os.path.join(root, f), 0o644)


def configure_sudo_rules():
    """Write sudoers entries for dev and ops with the expected commands and NOPASSWD."""
    sudo_dir = "/etc/sudoers.d"
    os.makedirs(sudo_dir, exist_ok=True)

    ops_path = os.path.join(sudo_dir, "ops")
    dev_path = os.path.join(sudo_dir, "dev")

    # %group means "members of this group"
    ops_lines = [
        "# Allow ops to run systemctl and journalctl without a password\n",
        "%ops ALL=(ALL) NOPASSWD: /bin/systemctl, /bin/journalctl\n",
    ]

    dev_lines = [
        "# Allow dev to run docker without a password\n",
        "%dev ALL=(ALL) NOPASSWD: /usr/bin/docker\n",
    ]

    with open(ops_path, "w", encoding="utf-8") as f:
        f.writelines(ops_lines)

    with open(dev_path, "w", encoding="utf-8") as f:
        f.writelines(dev_lines)

    # 0o440 is typical for sudoers includes
    os.chmod(ops_path, 0o440)
    os.chmod(dev_path, 0o440)

def configure_pam_wheel():
    """
    Replace the entire contents of /etc/pam.d/su with a minimal PAM configuration.

    The file must contain exactly these five lines in this order:
      1. auth sufficient pam_rootok.so
      2. auth required pam_wheel.so use_uid group=wheel
      3. auth sufficient pam_permit.so
      4. account sufficient pam_permit.so
      5. session sufficient pam_permit.so

    This completely replaces the file; no existing rules are preserved.
    """
    su_path = "/etc/pam.d/su"

    if not os.path.isfile(su_path):
        raise RuntimeError(f"{su_path} does not exist, cannot configure pam_wheel")

    # The exact minimal PAM configuration required
    # pam_rootok.so allows root to su without password
    # pam_wheel with required enforces wheel membership (fails if not in wheel)
    # pam_permit.so as sufficient ensures authentication completes when pam_wheel succeeds
    minimal_pam_config = """auth sufficient pam_rootok.so
auth required pam_wheel.so use_uid group=wheel
auth sufficient pam_permit.so
account sufficient pam_permit.so
session sufficient pam_permit.so
"""

    # Completely replace the file with the minimal configuration
    with open(su_path, "w", encoding="utf-8") as f:
        f.write(minimal_pam_config)

def create_manifest():
    """
    Create a manifest file at /var/lib/user-access/managed-users.txt that lists
    all managed users and their secondary group memberships.
    
    Format: user:uid:gid:home:shell:primary_group:secondary_groups
    where secondary_groups is a comma-separated list (or empty) of role groups,
    excluding the primary group.
    """
    managed_users = ["alice", "bob", "backup", "wheeluser", "auditor"]
    
    manifest_dir = "/var/lib/user-access"
    manifest_path = os.path.join(manifest_dir, "managed-users.txt")
    
    os.makedirs(manifest_dir, exist_ok=True)
    
    lines = []
    for username in managed_users:
        try:
            user = pwd.getpwnam(username)
            primary_group = grp.getgrgid(user.pw_gid).gr_name
            
            # Get secondary groups using id -nG, then exclude primary group
            # This matches the algorithm specified in task.yaml
            result = subprocess.run(
                ["id", "-nG", username],
                capture_output=True,
                text=True,
                check=True
            )
            all_groups = result.stdout.strip().split()
            # Remove primary group and sort lexicographically
            secondary_groups = sorted(g for g in all_groups if g != primary_group)
            
            # Format: user:uid:gid:home:shell:primary_group:secondary_groups
            secondary_str = ",".join(secondary_groups) if secondary_groups else ""
            line = f"{username}:{user.pw_uid}:{user.pw_gid}:{user.pw_dir}:{user.pw_shell}:{primary_group}:{secondary_str}\n"
            lines.append(line)
        except (KeyError, subprocess.CalledProcessError):
            # Skip users that don't exist or if id command fails
            continue
    
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    
    # Set ownership to root:root and permissions to 0640 (rw-r-----)
    root_uid = pwd.getpwnam("root").pw_uid
    root_gid = grp.getgrnam("root").gr_gid
    os.chown(manifest_path, root_uid, root_gid)
    os.chmod(manifest_path, 0o640)

def _print_usage():
    """Print a short help message to stderr."""
    print("usage: provision_helpers.py <command> [args...]", file=sys.stderr)
    print("commands:", file=sys.stderr)
    print("  ensure-group <group_name>", file=sys.stderr)
    print("  create-or-fix-user <username> <primary_group> <want_home> <shell>", file=sys.stderr)
    print("  install-skel", file=sys.stderr)
    print("  configure-sudo", file=sys.stderr)
    print("  configure-pam-wheel", file=sys.stderr)
    print("  copy-skel-to-homes", file=sys.stderr)
    print("  create-manifest", file=sys.stderr)

def main():
    """CLI dispatcher for solution.sh to call helper functions."""
    if len(sys.argv) < 2:
        _print_usage()
        sys.exit(1)

    command = sys.argv[1]

    if command == "ensure-group":
        if len(sys.argv) != 3:
            print("usage: provision_helpers.py ensure-group <group_name>", file=sys.stderr)
            sys.exit(1)
        ensure_group_exists(sys.argv[2])
    elif command == "create-or-fix-user":
        if len(sys.argv) < 6 or len(sys.argv) > 7:
            print("usage: provision_helpers.py create-or-fix-user <username> <primary_group> <want_home> <shell> [comment]", file=sys.stderr)
            sys.exit(1)
        comment = sys.argv[6] if len(sys.argv) == 7 else None
        create_or_fix_user(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], comment)
    elif command == "install-skel":
        if len(sys.argv) != 2:
            print("usage: provision_helpers.py install-skel", file=sys.stderr)
            sys.exit(1)
        install_custom_skel()
    elif command == "configure-sudo":
        if len(sys.argv) != 2:
            print("usage: provision_helpers.py configure-sudo", file=sys.stderr)
            sys.exit(1)
        configure_sudo_rules()
    elif command == "configure-pam-wheel":
        if len(sys.argv) != 2:
            print("usage: provision_helpers.py configure-pam-wheel", file=sys.stderr)
            sys.exit(1)
        configure_pam_wheel()
    elif command == "copy-skel-to-homes":
        if len(sys.argv) != 2:
            print("usage: provision_helpers.py copy-skel-to-homes", file=sys.stderr)
            sys.exit(1)
        copy_skel_to_existing_homes()
    elif command == "create-manifest":
        if len(sys.argv) != 2:
            print("usage: provision_helpers.py create-manifest", file=sys.stderr)
            sys.exit(1)
        create_manifest()
    else:
        print(f"unknown command: {command}", file=sys.stderr)
        _print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main()
