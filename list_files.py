"""
File List Scanner

This script recursively scans a directory and lists all files sorted by size
(from largest to smallest). It provides options to show progress, limit the
number of results, and export the results to a CSV file.

The script handles Unicode characters gracefully and skips files that cannot
be accessed due to permissions or other errors.
"""

import os
import sys
import argparse
from typing import List, Tuple


def human_size(num_bytes: int) -> str:
    """
    Convert bytes to human-readable format (MB or GB).
    
    Args:
        num_bytes: Size in bytes
        
    Returns:
        Human-readable string (e.g., "1.23 GB" or "456.78 MB")
    """
    gb = 1024 ** 3
    mb = 1024 ** 2
    if num_bytes >= gb:
        return f"{num_bytes / gb:.2f} GB"
    return f"{num_bytes / mb:.2f} MB"


def scan_files(root: str, show_progress: bool) -> List[Tuple[str, int]]:
    """
    Recursively scan a directory and collect all files with their sizes.
    
    Args:
        root: Root directory path to scan
        show_progress: If True, print progress messages during scanning
        
    Returns:
        List of tuples containing (file_path, file_size_in_bytes)
    """
    results: List[Tuple[str, int]] = []
    root = os.path.abspath(root)
    for dirpath, _, filenames in os.walk(root):
        if show_progress:
            # ASCII-only progress line
            print(f"Scanning: {dirpath}", flush=True)
        for name in filenames:
            fullpath = os.path.join(dirpath, name)
            try:
                size = os.path.getsize(fullpath)
                results.append((fullpath, size))
            except (FileNotFoundError, PermissionError, OSError):
                continue
    return results


def safe_print(line: str) -> None:
    """
    Print a line using stdout encoding, replacing unsupported characters.
    
    This function handles Unicode encoding errors gracefully by replacing
    characters that cannot be encoded in the console's encoding.
    
    Args:
        line: String to print
    """
    try:
        print(line)
    except UnicodeEncodeError:
        # Fallback if the console can't encode some chars
        sys.stdout.write(line.encode(sys.stdout.encoding or "utf-8", errors="replace").decode(sys.stdout.encoding or "utf-8", errors="replace") + "\n")


def main():
    """Main function to handle command-line arguments and scan files."""
    parser = argparse.ArgumentParser(
        description="Recursively scan a directory and list all files sorted by size (largest to smallest).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s
               Scan current directory and list all files sorted by size
  
  %(prog)s /path/to/directory
               Scan specified directory and list all files
  
  %(prog)s . --top 10
               Show only the 10 largest files in current directory
  
  %(prog)s /home/user --progress
               Scan with progress messages displayed during scanning
  
  %(prog)s . --csv results.csv
               Scan current directory and save results to CSV file
  
  %(prog)s /var/log --top 20 --csv log_files.csv
               Show top 20 largest files and save all results to CSV

Output Format:
  Files are displayed with their human-readable size and full path:
     1.23 GB  |  /path/to/large/file.pdf
   456.78 MB  |  /path/to/medium/file.zip
  
  A summary is shown at the end with total file count and total size.

CSV Export:
  The CSV file contains three columns:
  - size_bytes: File size in bytes (numeric)
  - size_human: File size in human-readable format
  - path: Full path to the file
  
  All files are included in the CSV, regardless of the --top limit.
        """
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Root directory to scan (default: current directory)"
    )
    parser.add_argument(
        "-p", "--progress",
        action="store_true",
        help="Display progress messages while scanning directories"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=0,
        metavar="N",
        help="Show only the N largest files (default: 0 = show all files)"
    )
    parser.add_argument(
        "--csv",
        metavar="OUTPUT.csv",
        help="Export results to a CSV file. All files are included regardless of --top limit"
    )
    args = parser.parse_args()

    root = args.path
    if not os.path.exists(root):
        safe_print(f"ERROR: Path does not exist: {root}")
        sys.exit(1)
    if not os.path.isdir(root):
        safe_print(f"ERROR: Not a directory: {root}")
        sys.exit(1)

    files = scan_files(root, show_progress=args.progress)
    if not files:
        safe_print("No files found (or no read permissions).")
        sys.exit(0)

    files.sort(key=lambda t: t[1], reverse=True)
    to_show = files if args.top <= 0 else files[:args.top]

    safe_print("\nFiles sorted by size (largest -> smallest):\n")
    width = max(12, max(len(human_size(sz)) for _, sz in to_show))
    for path, sz in to_show:
        safe_print(f"{human_size(sz):>{width}}  |  {path}")

    total_files = len(files)
    total_bytes = sum(sz for _, sz in files)
    safe_print("\nSummary:")
    safe_print(f"  Total files: {total_files}")
    safe_print(f"  Total size:  {human_size(total_bytes)}")

    if args.csv:
        try:
            import csv
            with open(args.csv, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["size_bytes", "size_human", "path"])
                for path, sz in files:
                    w.writerow([sz, human_size(sz), path])
            safe_print(f"\nCSV file saved at: {os.path.abspath(args.csv)}")
        except Exception as e:
            safe_print(f"\nFailed to save CSV: {e}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    main()
