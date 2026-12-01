"""Read-only checks for numbered VFX image sequences."""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

EXTENSIONS = {".exr", ".dpx", ".png", ".tif", ".tiff", ".jpg", ".jpeg", ".tga", ".webp"}
PATTERN = re.compile(r"(.*?)([0-9]+)$")


def inspect(directory, recursive=False, start=None, end=None):
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    if any(n is not None and n < 0 for n in (start, end)):
        raise ValueError("frame bounds must be nonnegative")
    if start is not None and end is not None and start > end:
        raise ValueError("start must not exceed end")
    groups = defaultdict(lambda: defaultdict(list))

    def scan(folder):
        for path in sorted(folder.iterdir()):
            if path.is_symlink():
                continue
            if path.is_dir():
                if recursive:
                    scan(path)
                continue
            if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
                continue
            match = PATTERN.fullmatch(path.stem)
            if match:
                prefix, digits = match.groups()
                key = (path.parent.relative_to(root).as_posix(), prefix, path.suffix.lower())
                groups[key][int(digits)].append((path.name, len(digits), path.stat().st_size))

    scan(root)
    report = []
    for (folder, prefix, extension), frames in sorted(groups.items()):
        numbers = sorted(frames)
        low = start if start is not None else min(numbers[0], end) if end is not None else numbers[0]
        high = end if end is not None else max(numbers[-1], low)
        gaps = []
        cursor = low
        for n in numbers:
            if not low <= n <= high:
                continue
            if n > cursor:
                gaps.append([cursor, n - 1])
            cursor = n + 1
        if cursor <= high:
            gaps.append([cursor, high])
        padded = [w for n in numbers for _, w, _ in frames[n] if w > len(str(n))]
        inconsistent = bool(padded and any(w != max(max(padded), len(str(n)))
                                          for n in numbers for _, w, _ in frames[n]))
        report.append({
            "folder": folder, "prefix": prefix, "extension": extension,
            "first": numbers[0], "last": numbers[-1], "unique_frames": len(numbers),
            "expected_range": [low, high], "missing_ranges": gaps,
            "missing_count": sum(b - a + 1 for a, b in gaps),
            "duplicates": {str(n): [e[0] for e in frames[n]] for n in numbers if len(frames[n]) > 1},
            "inconsistent_padding": inconsistent,
            "zero_byte_files": [name for n in numbers for name, _, size in frames[n] if size == 0],
            "outside_range": [n for n in numbers if n < low or n > high],
        })
    return report


def has_issues(report):
    return not report or any(item["missing_count"] or item["duplicates"] or
                             item["inconsistent_padding"] or item["zero_byte_files"] or
                             item["outside_range"] for item in report)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = inspect(args.directory, args.recursive, args.start, args.end)
    except (OSError, ValueError) as exc:
        print(f"FrameSentry: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if not report:
            print("No numbered image sequences found.")
        for item in report:
            print(f"{item['folder']}/{item['prefix']}*{item['extension']}: "
                  f"{item['unique_frames']} frames, {item['missing_count']} missing")
            for a, b in item["missing_ranges"]:
                print(f"  Missing: {a}" if a == b else f"  Missing: {a}-{b}")
            for key in ("duplicates", "inconsistent_padding", "zero_byte_files", "outside_range"):
                if item[key]:
                    print(f"  {key}: {item[key]}")
    return int(has_issues(report))


if __name__ == "__main__":
    raise SystemExit(main())
