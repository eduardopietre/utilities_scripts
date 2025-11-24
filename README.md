# Python Utilities Scripts

A collection of Python utility scripts for file management, PDF processing, and other tasks.

## Requirements

Install Python dependencies:

```
pip install -r requirements.txt
```

## Scripts

### list_files.py

Recursively scans a directory and lists all files sorted by size from largest to smallest. Skips files that cannot be accessed due to permissions.

**Usage:**

```
python list_files.py [path] [options]
```

**Arguments:**

- `path` - Root directory to scan (optional, defaults to current directory)
- `--progress`, `-p` - Display progress messages while scanning
- `--top N` - Show only the N largest files (default: 0 = show all)
- `--csv OUTPUT.csv` - Export results to CSV file

**Examples:**

```
python list_files.py
python list_files.py /path/to/directory
python list_files.py . --top 10
python list_files.py /home/user --progress
python list_files.py . --csv results.csv
python list_files.py /var/log --top 20 --csv log_files.csv
```

**Output:**

Files are displayed with human-readable size and full path. A summary shows total file count and total size. CSV export includes all files regardless of --top limit.

---

### mpdfconverter.py

Converts MP4 video files to PDF format and performs OCR (Optical Character Recognition) on the resulting PDFs. Uses Mp4ToPDF for conversion and ocrmypdf for OCR processing in a separate thread.

**Requirements:**

- Mp4ToPDF must be installed and available in PATH
- ocrmypdf: `pip install ocrmypdf`
- Tesseract OCR: Required by ocrmypdf (install separately)

**PATH Setup:**

Add Mp4ToPDF executable to your system PATH. On Windows, ensure the directory containing Mp4ToPDF.exe is in your PATH environment variable.

**Usage:**

```
python mpdfconverter.py <directory>
```

**Arguments:**

- `directory` - Directory containing MP4 files to convert

**Examples:**

```
python mpdfconverter.py /path/to/videos
python mpdfconverter.py .
```

**Process:**

1. Scans directory for .mp4 files
2. Converts each MP4 to PDF using Mp4ToPDF
3. Applies OCR to each PDF using ocrmypdf with Portuguese language support
4. OCR processing runs in a separate thread for parallel processing

Original MP4 files are not deleted.

---

### optimize_pdfs_gs.py

Recursively scans a directory tree for PDF files and optimizes them using Ghostscript. Original files are replaced only if the optimized version is smaller. Supports multiple optimization presets, parallel processing, dry-run mode, and automatic backups.

**Requirements:**

- Ghostscript must be installed and available in PATH
- On Windows: gswin64c.exe or gswin32c.exe
- On Linux/Mac: gs
- tqdm: Included in requirements.txt

**PATH Setup:**

Install Ghostscript and ensure the executable is in your PATH:
- Windows: Add Ghostscript bin directory to PATH (e.g., `C:\Program Files\gs\gs10.x.x\bin`)
- Linux: Install via package manager (e.g., `apt-get install ghostscript` or `yum install ghostscript`)
- Mac: Install via Homebrew: `brew install ghostscript`

**Usage:**

```
python optimize_pdfs_gs.py <root> [options]
```

**Arguments:**

- `root` - Root directory to scan recursively for PDF files
- `--preset` - Ghostscript preset: screen, ebook (default), printer, prepress, default
- `--dpi` - Target DPI for image downsampling (default: 150)
- `--compat` - PDF compatibility level: 1.4, 1.5, 1.6 (default), 1.7
- `--workers N` - Number of worker threads for parallel processing (0 = sequential)
- `--dry-run` - Test optimization without replacing files
- `--backup` - Create .bak backup files before replacing originals

**Presets:**

- screen - 72 DPI, smallest file size, lowest quality (web viewing)
- ebook - ~150 DPI, balanced size/quality (default, e-readers)
- printer - ~300 DPI, higher quality (printing)
- prepress - Highest quality, largest size (professional printing)
- default - Ghostscript default settings

**Examples:**

```
python optimize_pdfs_gs.py /path/to/documents
python optimize_pdfs_gs.py . --preset screen --dpi 72
python optimize_pdfs_gs.py /docs --preset printer --dpi 300 --backup
python optimize_pdfs_gs.py /pdfs --dry-run
python optimize_pdfs_gs.py /large_folder --workers 4
```

**Notes:**

Files are only replaced if the optimized version is smaller. Original files are replaced atomically to prevent corruption. Use --dry-run first to estimate potential space savings.
Backup files before running.

---

### pdfmerger.py

Merges multiple PDF files into a single output PDF file. Pages from all input files are combined in the order they are specified.

**Requirements:**

- pdfrw: Included in requirements.txt

**Usage:**

```
python pdfmerger.py <file1> <file2> ... <output>
```

**Arguments:**

- `files` - One or more PDF files to merge. The last file specified is used as the output file.

**Examples:**

```
python pdfmerger.py file1.pdf file2.pdf output.pdf
python pdfmerger.py doc1.pdf doc2.pdf doc3.pdf merged.pdf
python pdfmerger.py *.pdf combined.pdf
```

**Note:**

At least two files are required (one or more input files and one output file). Pages are combined in the order specified on the command line.

---

### pdfrangex.py

Extracts specific pages from a PDF file based on a flexible range specification. Pages are numbered starting from 1.

**Requirements:**

- pdfrw: Included in requirements.txt

**Usage:**

```
python pdfrangex.py <input_file> <range_spec>
```

**Arguments:**

- `input_file` - Path to the input PDF file
- `range_spec` - Range specification string

**Range Specification Format:**

- Ranges: Use "start_end" to specify inclusive ranges (e.g., "1_10" for pages 1-10)
- Additions: Use "+page" to add specific pages (e.g., "+15" to add page 15)
- Exclusions: Use "-page" to exclude specific pages (e.g., "-3" to exclude page 3)

**Examples:**

```
python pdfrangex.py input.pdf "1_10"
python pdfrangex.py input.pdf "1_10+15+20"
python pdfrangex.py input.pdf "1_20-5-10"
python pdfrangex.py input.pdf "1_10+15-3"
```

**Note:**

The output file overwrites the input file with the extracted pages.

---

### sweep_and_delete_by_extension.py

Recursively scans a directory tree for files matching a specific extension and optionally deletes them. Includes safety features with double confirmation prompts.

**Usage:**

```
python sweep_and_delete_by_extension.py <root> [options]
```

**Arguments:**

- `root` - Root directory to scan recursively for files
- `--ext` - File extension to match (default: .mp4). Case-insensitive, leading dot optional
- `--print-list` - Print the complete file list with sizes before deletion confirmation

**Examples:**

```
python sweep_and_delete_by_extension.py /path/to/documents --ext .mp4
python sweep_and_delete_by_extension.py . --ext mp4 --print-list
python sweep_and_delete_by_extension.py /downloads --ext .tmp
python sweep_and_delete_by_extension.py /media --ext .avi
```

**Safety Features:**

- Double confirmation required (both default to "No")
- Shows summary of files found and total size before deletion
- Use --print-list to see all files before confirming
- Press Ctrl+C at any time to abort

**Warning:**

File deletion is IRREVERSIBLE. Files are permanently deleted and cannot be recovered from the recycle bin/trash. Always use --print-list first to verify the files you're about to delete.

**Extension Matching:**

- Case-insensitive (e.g., .MP4 matches .mp4)
- Leading dot is optional (e.g., "mp4" is treated as ".mp4")

---

## License

MIT License

Copyright 2025

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
