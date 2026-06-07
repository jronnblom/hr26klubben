#!/usr/bin/env python3

from pathlib import Path
import re
import shutil
import sys

SOURCE_SITE = Path("www.hr26klubben.se")
OLD_DOMAIN_SITE = Path("gamla.hr26klubben.se")
CLEAN_SITE = Path("www-clean")

EXTERNAL_TARGET = CLEAN_SITE / "_external" / "gamla.hr26klubben.se"

TEXT_EXTENSIONS = {
    ".html",
    ".htm",
    ".css",
    ".js",
    ".xml",
    ".txt",
    ".json",
    ".map",
}

REPLACEMENTS = [
    # Full old-domain URLs first
    ("https://gamla.hr26klubben.se/", "/_external/gamla.hr26klubben.se/"),
    ("http://gamla.hr26klubben.se/", "/_external/gamla.hr26klubben.se/"),

    # Local absolute path created by wget/curl mirror
    ("/gamla.hr26klubben.se/", "/_external/gamla.hr26klubben.se/"),

    # Main domain should become root-relative
    ("https://www.hr26klubben.se/", "/"),
    ("http://www.hr26klubben.se/", "/"),
    ("https://hr26klubben.se/", "/"),
    ("http://hr26klubben.se/", "/"),
]


def prepare_clean_copy() -> None:
    if not SOURCE_SITE.exists():
        print(f"ERROR: Source site directory not found: {SOURCE_SITE}")
        sys.exit(1)

    if not OLD_DOMAIN_SITE.exists():
        print(f"ERROR: Old domain directory not found: {OLD_DOMAIN_SITE}")
        sys.exit(1)

    if CLEAN_SITE.exists():
        print(f"Removing existing clean directory: {CLEAN_SITE}")
        shutil.rmtree(CLEAN_SITE)

    print(f"Copying {SOURCE_SITE} -> {CLEAN_SITE}")
    shutil.copytree(SOURCE_SITE, CLEAN_SITE)

    print(f"Creating external asset directory: {EXTERNAL_TARGET}")
    EXTERNAL_TARGET.parent.mkdir(parents=True, exist_ok=True)

    print(f"Copying {OLD_DOMAIN_SITE} -> {EXTERNAL_TARGET}")
    shutil.copytree(OLD_DOMAIN_SITE, EXTERNAL_TARGET)


def is_text_file(path: Path) -> bool:
    return path.suffix.lower() in TEXT_EXTENSIONS


def read_text_file(path: Path):
    for encoding in ("utf-8", "latin-1"):
        try:
            return path.read_text(encoding=encoding), encoding
        except UnicodeDecodeError:
            continue
    return None, None


def rewrite_content(content: str) -> str:
    updated = content

    for old, new in REPLACEMENTS:
        updated = updated.replace(old, new)

    # Repair accidental previous bad rewrites if the script is run on an already modified copy
    updated = updated.replace(
        "/_external/_external/gamla.hr26klubben.se/",
        "/_external/gamla.hr26klubben.se/",
    )

    # Collapse repeated slashes in local paths only.
    # This avoids damaging http:// and https://.
    updated = re.sub(r"(?<!:)//+", "/", updated)

    return updated


def rewrite_file(path: Path) -> bool:
    original, encoding = read_text_file(path)

    if original is None:
        print(f"Skipping unreadable text file: {path}")
        return False

    updated = rewrite_content(original)

    if updated != original:
        path.write_text(updated, encoding=encoding)
        return True

    return False


def rewrite_all_files() -> int:
    changed = 0

    for path in CLEAN_SITE.rglob("*"):
        if path.is_file() and is_text_file(path):
            if rewrite_file(path):
                print(f"rewrote {path}")
                changed += 1

    return changed


def report_remaining_references() -> None:
    checks = [
        "gamla.hr26klubben.se",
        "www.hr26klubben.se",
        "http://",
        "https://",
        "_external/_external",
    ]

    print("\nReference check:")
    for needle in checks:
        matches = []

        for path in CLEAN_SITE.rglob("*"):
            if not path.is_file() or not is_text_file(path):
                continue

            content, _ = read_text_file(path)
            if content and needle in content:
                matches.append(path)

        if matches:
            print(f"  Found {needle!r} in {len(matches)} file(s)")
            for match in matches[:10]:
                print(f"    {match}")
            if len(matches) > 10:
                print(f"    ... and {len(matches) - 10} more")
        else:
            print(f"  OK: no {needle!r}")


def main() -> None:
    prepare_clean_copy()

    changed = rewrite_all_files()

    print(f"\nDone. Rewrote {changed} file(s).")

    report_remaining_references()

    print("\nTest with:")
    print("  cd www-clean")
    print("  python3 -m http.server 8080")
    print("")
    print("Then open:")
    print("  http://localhost:8080/")


if __name__ == "__main__":
    main()
