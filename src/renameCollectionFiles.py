import argparse
import os
import re
import sys

TEMP_PREFIX = "__tmp_rename_"


def natural_sort_key(filename):
    """Sorts strings with embedded numbers in human order (e.g., 2 before 10)."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", filename)
    ]


def rename_files_in_folder(folder_path, title_prefix, dry_run=False):
    """
    Renames all files inside a single folder to:
        <title_prefix> <folder_name> 0001<ext>
    using a two-pass rename to avoid filename collisions.
    """
    folder_name = os.path.basename(folder_path)

    try:
        files = [
            f
            for f in os.listdir(folder_path)
            if os.path.isfile(os.path.join(folder_path, f))
            and not f.startswith(".")
        ]
    except OSError as e:
        print(f"  Error reading directory '{folder_path}': {e}")
        return 0

    if not files:
        return 0

    files.sort(key=natural_sort_key)
    print(f"\nProcessing folder '{folder_name}' ({len(files)} files)...")

    if dry_run:
        for idx, old_name in enumerate(files, start=1):
            _, ext = os.path.splitext(old_name)
            final_name = f"{title_prefix} {folder_name} {idx:04d}{ext}"
            print(f"  [DRY RUN] {old_name} -> {final_name}")
        return len(files)

    # Pass 1: Move files to temporary names so existing names never collide
    staged_files = []
    for idx, old_name in enumerate(files, start=1):
        _, ext = os.path.splitext(old_name)
        temp_name = f"{TEMP_PREFIX}{idx:04d}{ext}"
        old_path = os.path.join(folder_path, old_name)
        temp_path = os.path.join(folder_path, temp_name)

        try:
            os.rename(old_path, temp_path)
            staged_files.append((temp_name, old_name, ext))
        except OSError as e:
            print(f"  ERROR staging '{old_name}': {e}")

    # Pass 2: Rename staged files to final sequential format starting at 0001
    renamed_count = 0
    for idx, (temp_name, original_name, ext) in enumerate(staged_files, start=1):
        final_name = f"{title_prefix} {folder_name} {idx:04d}{ext}"
        temp_path = os.path.join(folder_path, temp_name)
        final_path = os.path.join(folder_path, final_name)

        try:
            os.rename(temp_path, final_path)
            print(f"  {original_name} -> {final_name}")
            renamed_count += 1
        except OSError as e:
            print(f"  ERROR finalizing '{temp_name}' -> '{final_name}': {e}")

    return renamed_count


def traverse_and_rename(source_dir, title_prefix, dry_run=False):
    total_renamed = 0
    for root, dirs, _ in os.walk(source_dir):
        dirs.sort(key=natural_sort_key)
        total_renamed += rename_files_in_folder(root, title_prefix, dry_run=dry_run)
    return total_renamed


def main():
    parser = argparse.ArgumentParser(
        description='Recursively rename files to "<prefix> <directory> 00##" starting at 01 per directory.'
    )
    parser.add_argument(
        "-d",
        "--source_dir",
        default=None,
        help="Root directory containing subdirectories to rename.",
    )
    parser.add_argument(
        "-p",
        "--prefix",
        default=None,
        help='Title prefix (e.g., "The Salem Leader" or "The Salem Democrat").',
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without renaming any files.",
    )
    args = parser.parse_args()

    source_dir = args.source_dir
    if not source_dir:
        source_dir = input("Please enter the source directory path: ").strip()

    title_prefix = args.prefix
    if not title_prefix:
        title_prefix = input(
            'Please enter the title prefix (e.g., "The Salem Leader"): '
        ).strip()

    if not title_prefix:
        print("Error: Title prefix cannot be blank.")
        sys.exit(1)

    source_dir = os.path.abspath(source_dir)
    if not os.path.isdir(source_dir):
        print(f"Error: Directory not found at '{source_dir}'")
        sys.exit(1)

    print("-" * 60)
    print(f"Starting recursive rename in: {source_dir}")
    print(f'Target format: "{title_prefix} <directory> 00##.<ext>"')
    if args.dry_run:
        print("Mode: DRY RUN (no files will be modified)")
    print("-" * 60)

    total = traverse_and_rename(source_dir, title_prefix, dry_run=args.dry_run)

    print("-" * 60)
    label = "would be renamed" if args.dry_run else "renamed"
    print(f"Complete. Total files {label}: {total}")
    print("-" * 60)


if __name__ == "__main__":
    main()