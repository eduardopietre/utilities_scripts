"""
MP4 to PDF Converter with OCR

This script converts MP4 video files to PDF format and performs OCR (Optical
Character Recognition) on the resulting PDFs. The conversion process uses
Mp4ToPDF tool, and OCR is performed using ocrmypdf in a separate thread.

The script processes files in a directory, converting each MP4 file to PDF
and then applying OCR to make the PDF text searchable.

Requirements:
    - Mp4ToPDF: Must be available in PATH
    - ocrmypdf: Must be installed (pip install ocrmypdf)
    - Tesseract OCR: Required by ocrmypdf
"""

import argparse
import os
import subprocess
import sys
import time
import queue
from pathlib import Path
from threading import Thread
from typing import List, Optional

END = "END"


def custom_print(text: str) -> None:
    """
    Print text with filtered error messages and normalized line endings.
    
    Args:
        text: Text to print
    """
    if text:
        # Filter out common error messages that are not critical
        to_filter = [
            "[WinError 2] The system cannot find the file specified",
            "[WinError 2] O sistema no pode encontrar o arquivo especificado"
        ]
        for content in to_filter:
            if content in text:
                text = text.replace(content, "")

        # Normalize multiple consecutive line breaks
        while "\r\n\r\n" in text:
            text = text.replace("\r\n\r\n", "\r\n")

        print(text)


def run_line(params: List[str], cwd: Optional[str] = None) -> List[bytes]:
    """
    Run a command-line program and print its output.
    
    Args:
        params: Command and arguments as a list
        cwd: Working directory for the command (optional)
        
    Returns:
        List containing [stdout_bytes, stderr_bytes]
    """
    result = subprocess.run(params, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    stdout = str(result.stdout, 'utf-8', 'ignore')
    stderr = str(result.stderr, 'utf-8', 'ignore')

    custom_print(stdout)
    custom_print(stderr)
    return [result.stdout, result.stderr]


class DoOCR(Thread):
    """
    Thread class that performs OCR on PDF files from a queue.
    
    Processes PDF files as they are added to the queue, applying OCR
    using ocrmypdf with Portuguese language support.
    """

    def __init__(self, shared_queue: queue.Queue, base_path: str):
        """
        Initialize the OCR thread.
        
        Args:
            shared_queue: Queue containing PDF file paths to process
            base_path: Base directory path for file operations
        """
        super().__init__()
        self.queue = shared_queue
        self.base_path = base_path

    def run(self) -> None:
        """Process PDF files from the queue and apply OCR."""
        while True:
            data = self.queue.get()
            print(f"Processing OCR for: {data}")

            if data == END:
                break

            time.sleep(0.5)

            # Run OCR with Portuguese language
            run_line(["ocrmypdf", "-l", "por", data, data], self.base_path)

            time.sleep(0.5)


def mp4_files_at_path(base_path: str) -> List[str]:
    """
    Find all MP4 files in a directory.
    
    Args:
        base_path: Directory path to search
        
    Returns:
        List of full paths to MP4 files
    """
    files = os.listdir(base_path)
    files = [os.path.join(base_path, f) for f in files]
    files = [f for f in files if os.path.isfile(f)]
    files = [f for f in files if f.endswith(".mp4")]
    return files


class Converter:
    """
    Main converter class that handles MP4 to PDF conversion and OCR processing.
    
    Uses a separate thread for OCR to allow parallel processing of conversion
    and OCR operations.
    """

    def __init__(self, base_path: str):
        """
        Initialize the converter.
        
        Args:
            base_path: Directory containing MP4 files to convert
        """
        self.base_path = base_path
        self.files = mp4_files_at_path(self.base_path)
        self.queue = queue.Queue()
        self.ocr_thread = DoOCR(self.queue, self.base_path)
        self.ocr_thread.start()

    def convert(self) -> None:
        """
        Convert all MP4 files to PDF and queue them for OCR processing.
        
        For each MP4 file:
        1. Converts to PDF using Mp4ToPDF
        2. Renames the output file appropriately
        3. Queues the PDF for OCR processing
        """
        for file in self.files:
            print(f"Converting file: {file}")
            run_line(["Mp4ToPDF", file], self.base_path)

            # Clean up output filename
            outputed = file.replace(".\\", "") + ".pdf"
            as_pdf = outputed.replace(".mp4.", ".")
            
            # Rename if output filename is different
            if outputed != as_pdf and os.path.exists(outputed):
                os.rename(outputed, as_pdf)

            self.queue.put(as_pdf)

        # Signal OCR thread to stop
        self.queue.put(END)
        self.ocr_thread.join()


def main():
    """Main function to handle command-line arguments and start conversion."""
    parser = argparse.ArgumentParser(
        description="Convert MP4 video files to PDF and apply OCR for text searchability.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/videos
               Convert all MP4 files in the directory to PDF with OCR
  
  %(prog)s .
               Convert MP4 files in the current directory

Requirements:
  - Mp4ToPDF: Must be installed and available in PATH
  - ocrmypdf: Install with 'pip install ocrmypdf'
  - Tesseract OCR: Required by ocrmypdf (install separately)

Process:
  1. Scans the directory for .mp4 files
  2. Converts each MP4 to PDF using Mp4ToPDF
  3. Applies OCR to each PDF using ocrmypdf (Portuguese language)
  4. OCR processing runs in a separate thread for parallel processing

Note: The script processes files sequentially for conversion, but OCR
      operations run in parallel. Original MP4 files are not deleted.
        """
    )
    parser.add_argument(
        "directory",
        help="Directory containing MP4 files to convert"
    )
    
    args = parser.parse_args()
    
    base_path = Path(args.directory).resolve()
    
    if not base_path.exists():
        print(f"ERROR: Directory does not exist: {base_path}", file=sys.stderr)
        sys.exit(1)
    
    if not base_path.is_dir():
        print(f"ERROR: Path is not a directory: {base_path}", file=sys.stderr)
        sys.exit(1)
    
    converter = Converter(str(base_path))
    converter.convert()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user. Exiting.", file=sys.stderr)
        sys.exit(130)
