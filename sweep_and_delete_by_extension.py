"""
File Sweeper and Deleter by Extension

This script recursively scans a directory tree for files matching a specific
extension and optionally deletes them. The script includes safety features:
- Double confirmation prompts (defaults to "No")
- Summary of files found and total size
- Option to print the full file list before deletion
- Detailed deletion summary

WARNING: File deletion is IRREVERSIBLE. Files are permanently deleted and
cannot be recovered from the recycle bin/trash.
"""

import argparse
from pathlib import Path
import sys
from typing import List, Optional, Tuple


def human_size(num_bytes: int) -> str:
    """
    Convert bytes to human-readable format.
    
    Args:
        num_bytes: Size in bytes
        
    Returns:
        Human-readable string (e.g., "1.23 MB", "456.78 GB")
    """
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for u in units:
        if size < 1024 or u == units[-1]:
            return f"{size:.2f} {u}"
        size /= 1024.0
    return "0 B"


def gather_files(root: Path, ext: str) -> List[Path]:
    """
    Recursively gather all files with a specific extension.
    
    Args:
        root: Root directory to search
        ext: File extension (case-insensitive, leading dot optional)
        
    Returns:
        List of Path objects for matching files
    """
    # Case-insensitive suffix check
    ext = ext if ext.startswith(".") else "." + ext
    ext_lower = ext.lower()
    results: List[Path] = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() == ext_lower:
            results.append(p)
    return results


def yes_no_prompt(question: str, default_no: bool = True) -> bool:
    """
    Prompt user with a yes/no question.
    
    Args:
        question: Question text to display
        default_no: If True, default answer is "No" (when Enter is pressed)
        
    Returns:
        True for yes, False for no
    """
    prompt = " [y/N]: " if default_no else " [Y/n]: "
    while True:
        ans = input(question + prompt).strip().lower()
        if ans == "" and default_no:
            return False
        if ans in ("y", "yes"):
            return True
        if ans in ("n", "no", ""):
            return False
        print("Please answer 'y' or 'n'.")


def delete_files(files: List[Path]) -> Tuple[int, int]:
    """
    Delete a list of files permanently.
    
    WARNING: This performs irreversible deletion. Files are not moved to
    recycle bin/trash and cannot be recovered.
    
    Args:
        files: List of file paths to delete
        
    Returns:
        Tuple of (deleted_count, error_count)
    """
    deleted = 0
    errors = 0
    for f in files:
        try:
            # Irreversible deletion (no recycle bin)
            f.unlink()
            deleted += 1
        except Exception as e:
            errors += 1
            print(f"ERROR: failed to delete '{f}': {e}", file=sys.stderr)
    return deleted, errors


def main():
    """Main function to handle command-line arguments and delete files."""
    parser = argparse.ArgumentParser(
        description="Recursively scan for files by extension and optionally delete them with double confirmation.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/documents --ext .mp4
               Scan for .mp4 files and show summary (default: asks for deletion)
  
  %(prog)s . --ext mp4 --print-list
               Scan current directory, print full file list before deletion prompt
  
  %(prog)s /downloads --ext .tmp
               Find and optionally delete all .tmp files
  
  %(prog)s /media --ext .avi
               Find and optionally delete all .avi video files

Safety Features:
  - Double confirmation required (both default to "No")
  - Shows summary of files found and total size before deletion
  - Use --print-list to see all files before confirming
  - Press Ctrl+C at any time to abort

WARNING:
  File deletion is IRREVERSIBLE. Files are permanently deleted and cannot
  be recovered from the recycle bin/trash. Always use --print-list first
  to verify the files you're about to delete.

Extension Matching:
  - Case-insensitive (e.g., .MP4 matches .mp4)
  - Leading dot is optional (e.g., "mp4" is treated as ".mp4")
        """
    )
    parser.add_argument(
        "root",
        help="Root directory to scan recursively for files"
    )
    parser.add_argument(
        "--ext",
        default=".mp4",
        help="File extension to match (default: .mp4). Case-insensitive; leading dot optional."
    )
    parser.add_argument(
        "--print-list",
        action="store_true",
        help="Print the complete file list with sizes before asking for deletion confirmation"
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists() or not root.is_dir():
        print(f"Root folder does not exist or is not a directory: {root}", file=sys.stderr)
        sys.exit(1)

    files = gather_files(root, args.ext)
    total_bytes = sum(f.stat().st_size for f in files)
    print("=== Scan Summary ===")
    print(f"Root:          {root}")
    print(f"Extension:     {args.ext if args.ext.startswith('.') else '.' + args.ext} (case-insensitive)")
    print(f"Files found:   {len(files)}")
    print(f"Total size:    {human_size(total_bytes)}")

    if not files:
        print("No files matched. Exiting.")
        return

    if args.print_list:
        print("\n--- File list ---")
        for f in files:
            try:
                sz = human_size(f.stat().st_size)
            except Exception:
                sz = "N/A"
            print(f"{f}  ({sz})")
        print("--- End of list ---\n")

    # First confirmation (default: No)
    if not yes_no_prompt("Do you want to delete ALL listed files?", default_no=True):
        print("Aborted. No files were deleted.")
        return

    # Second confirmation with irreversible warning (default: No)
    warn = (
        f"This action is IRREVERSIBLE and will permanently delete {len(files)} files "
        f"with total size {human_size(total_bytes)}."
    )
    print(warn)
    if not yes_no_prompt("Are you absolutely sure you want to proceed?", default_no=True):
        print("Aborted at second confirmation. No files were deleted.")
        return

    # Proceed with deletion
    print("Deleting files...")
    deleted, errors = delete_files(files)
    print("\n=== Deletion Summary ===")
    print(f"Requested: {len(files)}")
    print(f"Deleted:   {deleted}")
    print(f"Errors:    {errors}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user. No further actions taken.", file=sys.stderr)
        sys.exit(130)
