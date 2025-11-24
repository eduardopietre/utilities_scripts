"""
PDF Optimizer using Ghostscript

This script recursively scans a directory tree for PDF files and optimizes them
using Ghostscript. The original files are replaced only if the optimized version
is smaller. The script supports multiple optimization presets, parallel processing,
dry-run mode, and automatic backups.

Requirements:
    - Ghostscript must be installed and available in PATH
    - On Windows: gswin64c.exe or gswin32c.exe
    - On Linux/Mac: gs

The script uses atomic file replacement to ensure data integrity and provides
progress feedback using tqdm.
"""

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
from tqdm import tqdm


def which_any(candidates: List[str]) -> Optional[str]:
    """
    Find the first available executable from a list of candidates.
    
    Args:
        candidates: List of executable names to search for
        
    Returns:
        Path to the first found executable, or None if none found
    """
    for c in candidates:
        exe = shutil.which(c)
        if exe:
            return exe
    return None


def size_fmt(n: int) -> str:
    """
    Format bytes as human-readable size string.
    
    Args:
        n: Size in bytes
        
    Returns:
        Human-readable string (e.g., "1.5 MB", "2.3 GB")
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def ratio(old: int, new: int) -> float:
    """
    Calculate percentage reduction between old and new sizes.
    
    Args:
        old: Original size in bytes
        new: New size in bytes
        
    Returns:
        Percentage reduction (0.0 to 100.0)
    """
    if old == 0:
        return 0.0
    return 100.0 * (old - new) / old


def optimize_with_ghostscript(src: Path, dst: Path, preset: str, dpi: int, compat: str) -> Tuple[bool, str]:
    """
    Optimize a PDF file using Ghostscript.
    
    Args:
        src: Source PDF file path
        dst: Destination PDF file path
        preset: Ghostscript preset (screen, ebook, printer, prepress, default)
        dpi: Target DPI for image downsampling
        compat: PDF compatibility level (e.g., "1.4", "1.5", "1.6", "1.7")
        
    Returns:
        Tuple of (success: bool, message: str)
        
    Presets:
        - screen: 72 DPI, smallest size, lowest quality
        - ebook: ~150 DPI, balanced size/quality
        - printer: ~300 DPI, higher quality
        - prepress: Highest quality, largest size
        - default: Ghostscript defaults
    """
    gs = which_any(["gs", "gswin64c.exe", "gswin32c.exe"])
    if not gs:
        return False, "Ghostscript not found in PATH (gs/gswin64c.exe/gswin32c.exe)."

    cmd = [
        gs,
        "-sDEVICE=pdfwrite",
        f"-dCompatibilityLevel={compat}",
        f"-dPDFSETTINGS=/{preset}",
        "-dEmbedAllFonts=true",
        "-dSubsetFonts=true",
        "-dDetectDuplicateImages=true",
        "-dCompressFonts=true",
        "-dDownsampleColorImages=true",
        "-dDownsampleGrayImages=true",
        "-dDownsampleMonoImages=true",
        f"-dColorImageResolution={dpi}",
        f"-dGrayImageResolution={dpi}",
        f"-dMonoImageResolution={dpi}",
        "-dAutoRotatePages=/None",
        "-dNOPAUSE",
        "-dBATCH",
        f"-sOutputFile={str(dst)}",
        str(src),
    ]
    try:
        completed = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if completed.returncode != 0 or not dst.exists():
            # Return part of stderr for easier debugging
            return False, f"Ghostscript failed: {completed.stderr.decode(errors='ignore')[:500]}"
        return True, "ok"
    except Exception as e:
        return False, f"Ghostscript exception: {e}"


def optimize_one(pdf_path: Path, preset: str, dpi: int, compat: str, dry_run: bool, backup: bool) -> Tuple[Path, bool, int, int, str]:
    """
    Optimize a single PDF file.
    
    Args:
        pdf_path: Path to the PDF file to optimize
        preset: Ghostscript preset
        dpi: Target DPI for image downsampling
        compat: PDF compatibility level
        dry_run: If True, don't replace the original file
        backup: If True, create a .bak backup before replacing
        
    Returns:
        Tuple of (path, improved, old_size, new_size, message)
        - improved: True if file was optimized and is smaller
        - old_size: Original file size in bytes
        - new_size: Optimized file size in bytes
    """
    old_size = pdf_path.stat().st_size
    tmp_out = Path(tempfile.gettempdir()) / f"opt_{pdf_path.stem}_{os.getpid()}.pdf"

    try:
        ok, msg = optimize_with_ghostscript(pdf_path, tmp_out, preset, dpi, compat)
        if not ok:
            return pdf_path, False, old_size, old_size, msg

        new_size = tmp_out.stat().st_size if tmp_out.exists() else old_size

        if new_size < old_size:
            if not dry_run:
                if backup:
                    try:
                        shutil.copy2(pdf_path, pdf_path.with_suffix(pdf_path.suffix + ".bak"))
                    except Exception:
                        pass
                # Atomic replacement in the same directory
                with tempfile.NamedTemporaryFile("wb", delete=False, dir=str(pdf_path.parent), suffix=".pdf") as tf:
                    with open(tmp_out, "rb") as fin:
                        shutil.copyfileobj(fin, tf)
                    tmp_final = Path(tf.name)
                os.replace(tmp_final, pdf_path)
            try:
                tmp_out.unlink(missing_ok=True)
            except Exception:
                pass
            return pdf_path, True, old_size, new_size, "OK"
        else:
            try:
                tmp_out.unlink(missing_ok=True)
            except Exception:
                pass
            return pdf_path, False, old_size, new_size, "No gain"
    except Exception as e:
        try:
            tmp_out.unlink(missing_ok=True)
        except Exception:
            pass
        return pdf_path, False, old_size, old_size, f"Error: {e}"


def find_pdfs(root: Path) -> List[Path]:
    """
    Recursively find all PDF files in a directory tree.
    
    Args:
        root: Root directory to search
        
    Returns:
        List of Path objects for all PDF files found
    """
    return [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"]


def main():
    """Main function to handle command-line arguments and optimize PDF files."""
    parser = argparse.ArgumentParser(
        description="Recursively optimize PDF files using Ghostscript, replacing originals only if smaller.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/documents
               Optimize all PDFs in the directory tree using default settings
  
  %(prog)s . --preset screen --dpi 72
               Optimize with screen preset (lowest quality, smallest size)
  
  %(prog)s /docs --preset printer --dpi 300 --backup
               Optimize with printer preset, create backups before replacing
  
  %(prog)s /pdfs --dry-run
               Test optimization without replacing files (see potential gains)
  
  %(prog)s /large_folder --workers 4
               Process files in parallel using 4 worker threads

Presets:
  screen    - 72 DPI, smallest file size, lowest quality (web viewing)
  ebook     - ~150 DPI, balanced size/quality (default, e-readers)
  printer   - ~300 DPI, higher quality (printing)
  prepress  - Highest quality, largest size (professional printing)
  default   - Ghostscript default settings

Notes:
  - Files are only replaced if the optimized version is smaller
  - Original files are replaced atomically to prevent corruption
  - Use --dry-run first to estimate potential space savings
  - Use --backup to create .bak files before replacement
  - Progress is shown with file name, sizes, and reduction percentage
        """
    )
    parser.add_argument(
        "root",
        type=str,
        help="Root directory to scan recursively for PDF files"
    )
    parser.add_argument(
        "--preset",
        type=str,
        default="ebook",
        choices=["screen", "ebook", "printer", "prepress", "default"],
        help="Ghostscript optimization preset (balance between size and quality)"
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Target DPI for image downsampling (default: 150)"
    )
    parser.add_argument(
        "--compat",
        type=str,
        default="1.6",
        help="PDF compatibility level (e.g., 1.4, 1.5, 1.6, 1.7)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="Number of worker threads for parallel processing (0 = sequential)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't replace files; only measure potential gains"
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Create .bak backup files before replacing originals"
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        print(f"ERROR: Directory does not exist: {root}", file=sys.stderr)
        sys.exit(1)

    pdfs = find_pdfs(root)
    if not pdfs:
        print("No PDF files found.")
        return

    pbar = tqdm(total=len(pdfs), desc="Optimizing PDFs (Ghostscript)", unit="pdf")
    results = []

    def _do(p: Path):
        return optimize_one(p, args.preset, args.dpi, args.compat, args.dry_run, args.backup)

    if args.workers and args.workers > 0:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_do, p): p for p in pdfs}
            for f in concurrent.futures.as_completed(futs):
                path, improved, old_s, new_s, msg = f.result()
                pbar.set_postfix(
                    file=path.name[:24],
                    old=size_fmt(old_s),
                    new=size_fmt(new_s),
                    gain=f"{ratio(old_s, new_s):.1f}%",
                    status=("✓" if improved else msg),
                )
                results.append((path, improved, old_s, new_s, msg))
                pbar.update(1)
    else:
        for p in pdfs:
            path, improved, old_s, new_s, msg = _do(p)
            pbar.set_postfix(
                file=path.name[:24],
                old=size_fmt(old_s),
                new=size_fmt(new_s),
                gain=f"{ratio(old_s, new_s):.1f}%",
                status=("✓" if improved else msg),
            )
            results.append((path, improved, old_s, new_s, msg))
            pbar.update(1)

    pbar.close()

    total_old = sum(r[2] for r in results)
    total_new = sum(r[3] if r[1] else r[2] for r in results)
    improved_n = sum(1 for r in results if r[1])

    print("\n=== SUMMARY ===")
    print(f"Files processed:  {len(results)}")
    print(f"Files improved:   {improved_n}")
    print(f"Total size before:  {size_fmt(total_old)}")
    print(f"Total size after:   {size_fmt(total_new)}")
    print(f"Total reduction:    {ratio(total_old, total_new):.1f}%")


if __name__ == "__main__":
    main()
