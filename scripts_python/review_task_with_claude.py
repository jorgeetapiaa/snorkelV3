#!/usr/bin/env python3
"""
Script to review Terminus / Terminal-Bench Edition 2 tasks using Claude Agent SDK
with the task reviewer skill (.claude/skills/terminal_bench_task_reviewer).
Resolves task directories under harbor_tasks/, tasks/ (legacy), or harbor_tasks_reviews/.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
)


def _repo_display_prefix(workspace_root: Path) -> str:
    """Path prefix shown to the model (repo folder name / relative path)."""
    return workspace_root.name


def resolve_task_directory(workspace_root: Path, task_arg: str) -> tuple[Path, str]:
    """
    Return (absolute_task_dir, posix_path_for_prompt).

    task_arg may be a short name (my-task) or a repo-relative path (harbor_tasks/my-task).
    """
    raw = task_arg.strip().strip("/")
    # Explicit repo-relative path
    candidate = (workspace_root / raw).resolve()
    if "/" in raw or raw.startswith("harbor_tasks") or raw.startswith("tasks"):
        if candidate.is_dir() and (candidate / "instruction.md").is_file():
            rel = candidate.relative_to(workspace_root)
            return candidate, rel.as_posix()
        if candidate.is_dir() and (candidate / "task.toml").is_file():
            rel = candidate.relative_to(workspace_root)
            return candidate, rel.as_posix()

    name_only = raw.removeprefix("tasks/").removeprefix("harbor_tasks/").removeprefix(
        "harbor_tasks_reviews/"
    )
    search_bases = ("harbor_tasks", "tasks", "harbor_tasks_reviews")
    for base in search_bases:
        d = (workspace_root / base / name_only).resolve()
        if d.is_dir():
            return d, f"{base}/{name_only}"
    raise FileNotFoundError(
        f"No task directory with instruction.md/task.toml under harbor_tasks/, "
        f"tasks/, or harbor_tasks_reviews/ for {task_arg!r} (resolved name {name_only!r})"
    )


async def review_task_with_claude_agent(display_path: str, workspace_root: Path) -> str:
    """
    Use Claude Agent SDK to review a task using the reviewer skill.
    
    Args:
        display_path: Repo-relative path to the task (e.g. harbor_tasks/my-task)
        workspace_root: Path to the workspace root (repository root)
    
    Returns:
        The review output from Claude
    """
    repo = _repo_display_prefix(workspace_root)
    task_path = f"{repo}/{display_path}"

    user_message = f"""Use the terminal-bench-task-reviewer skill to review the Terminus Edition 2 (Harbor) task at {task_path}.

IMPORTANT FORMATTING REQUIREMENTS:
1. Provide ONLY the final review report in your response
2. Do NOT include: intermediate steps, tool outputs, file listings, or debugging info
3. Use paths relative to workspace root that include the repository name
   - Format: '{repo}/harbor_tasks/hello-world/instruction.md' or '{repo}/harbor_tasks/hello-world/task.toml'
   - NOT: '/home/runner/work/.../absolute paths'
   - NOT: 'harbor_tasks/hello-world/...' without the leading repo folder name
4. For ALL issues, warnings, and suggestions:
   - Show the exact file path and line numbers
   - Include "Current code:" with a code block showing the actual problematic code
   - Include "Required fix:" or "Suggested fix:" with a code block showing the corrected code
   - Provide an explanation of why the change is needed

The review must include these sections:
1. Status (PASS/WARNING/FAIL)
2. Summary
3. Critical Issues (with before/after code examples)
4. Warnings (with before/after code examples)
5. Suggestions (with before/after code examples)
6. Overall Assessment

Example format for issues:
**Issue Title**
- **File:** `{repo}/harbor_tasks/task-name/file.ext` (lines X-Y)
- **Problem:** Description

**Current code:**
```language
actual problematic code here
```

**Required fix:**
```language
corrected code here
```

**Explanation:** Why this is needed"""

    # Configure agent options with project settings to enable skill discovery
    options = ClaudeAgentOptions(
        setting_sources=["user", "project"],  # Enable skill discovery from .claude/skills/
        max_turns=20,  # Should be enough for a review
        permission_mode="bypassPermissions",  # Auto-approve tool uses
    )
    
    # Run the agent and collect the review
    review_parts = []
    
    async with ClaudeSDKClient(options=options) as client:
        # Send the review request
        await client.query(user_message)
        
        # Collect text content from assistant messages
        async for msg in client.receive_response():
            # Extract text from AssistantMessage blocks
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        review_parts.append(block.text)
    
    # Join all text parts
    all_text = "\n\n".join(review_parts)
    
    # Extract the review report section (remove tool usage traces)
    review_markers = [
        "## Review Report:",
        "# Review Report:",
        "Review Report:",
    ]
    
    review_text = all_text
    for marker in review_markers:
        if marker in all_text:
            idx = all_text.find(marker)
            review_text = all_text[idx:]
            break
    
    return review_text


def format_for_github(review_output: str, task_name: str) -> str:
    """Format the review output for GitHub PR comments"""
    formatted = f"""## Task Review Report: `{task_name}`

---

{review_output}

---

<!-- claude-task-review-end -->
"""
    return formatted


async def main_async():
    """Async main function."""
    parser = argparse.ArgumentParser(
        description="Review Terminal-Bench tasks using Claude Agent SDK with the task reviewer skill"
    )
    parser.add_argument(
        "task",
        type=str,
        help="Task name or repo-relative path (e.g. 'my-task', 'harbor_tasks/my-task', "
        "'harbor_tasks_reviews/pkg/review-notes' if that folder is a full task copy)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="task-review-comment.md",
        help="Output file for the review (default: task-review-comment.md)"
    )
    parser.add_argument(
        "--workspace-root",
        type=str,
        default=".",
        help="Path to the workspace root"
    )
    
    args = parser.parse_args()
    
    # Get API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set", file=sys.stderr)
        sys.exit(1)
    
    # Resolve paths
    workspace_root = Path(args.workspace_root).resolve()
    
    try:
        task_path, display_path = resolve_task_directory(workspace_root, args.task)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        print(f"Workspace root: {workspace_root}", file=sys.stderr)
        for base in ("harbor_tasks", "tasks", "harbor_tasks_reviews"):
            d = workspace_root / base
            if d.is_dir():
                print(f"\nSome entries under {base}/:", file=sys.stderr)
                for item in sorted(d.iterdir())[:25]:
                    if item.is_dir():
                        print(f"  - {item.name}", file=sys.stderr)
                if sum(1 for _ in d.iterdir()) > 25:
                    print("  ...", file=sys.stderr)
        sys.exit(1)

    print(f"Reviewing task path: {display_path}")
    print(f"Task path: {task_path}")
    print(f"Workspace root: {workspace_root}")
    print("Skills will be loaded automatically from .claude/skills/")
    
    try:
        review_output = await review_task_with_claude_agent(display_path, workspace_root)
    except Exception as e:
        print(f"Error running Claude Agent: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Format for GitHub
    task_title = display_path.split("/")[-1]
    formatted_review = format_for_github(review_output, task_title)
    
    # Write output
    output_path = Path(args.output)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(formatted_review)
    
    print(f"\n✅ Review completed and saved to {output_path}")
    
    # Also print to stdout for debugging
    print("\n" + "="*80)
    print("REVIEW OUTPUT")
    print("="*80)
    print(formatted_review)
    
    return 0


def main():
    """Main entry point that runs the async main function."""
    return asyncio.run(main_async())


if __name__ == "__main__":
    sys.exit(main())

