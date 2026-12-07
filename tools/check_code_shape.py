"""Check the code's line limit and Ruff complexity from anywhere in the repository."""
import os
import subprocess
import sys
from pathlib import Path


def repository():
    result = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, check=True)
    return Path(os.fsdecode(result.stdout.removesuffix(b"\n")))


def tracked(root):
    result = subprocess.run(["git", "ls-files", "-z", "--", "src", "tests", "tools", "notch"],
                            cwd=root, capture_output=True, check=True)
    names = [os.fsdecode(name) for name in result.stdout.split(b"\0") if name]
    if "notch" not in names:
        raise ValueError("notch is not tracked")
    return [name for name in names if name == "notch" or name.endswith(".py")]


def check_lines(root, names):
    failed = False
    for name in names:
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{name}: tracked code is not a regular file")
        data = path.read_bytes()
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"{name}: code is not UTF-8") from error
        lines = data.count(b"\n") + bool(data and not data.endswith(b"\n"))
        if lines > 370:
            print(f"{name}: {lines} lines exceeds 370", file=sys.stderr)
            failed = True
    return failed


def main():
    try:
        root = repository()
        names = tracked(root)
        failed = check_lines(root, names)
        command = [sys.executable, "-m", "ruff", "check", "--select", "C901",
                   "--config", "lint.mccabe.max-complexity=9", "--isolated", "--ignore-noqa", "--no-cache",
                   "--", *names]
        # One call keeps every file together; an argument list over the system limit is refused.
        result = subprocess.run(command, cwd=root, stderr=subprocess.PIPE)
        if result.stderr:
            sys.stderr.buffer.write(result.stderr)
            return 2
        return int(failed or result.returncode != 0)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"code shape check failed: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(os.fsdecode(error.stderr).rstrip(), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
