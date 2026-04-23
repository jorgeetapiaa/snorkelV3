"""Skeleton CLI entry point. Implement the 'analyze' subcommand."""
import sys


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 cli.py analyze <matrices_dir>")
        sys.exit(1)
    command = sys.argv[1]
    if command == "analyze":
        matrices_dir = sys.argv[2]
        # TODO: implement analysis pipeline
        print(f"analyze command not yet implemented for {matrices_dir}")
        sys.exit(1)
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
