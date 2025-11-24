"""
PDF Range Extractor

This script extracts specific pages from a PDF file based on a flexible range specification.
Pages are numbered starting from 1.

Range Specification Format:
    - Ranges: Use "start_end" to specify inclusive ranges (e.g., "1_5" for pages 1-5)
    - Additions: Use "+page" to add specific pages (e.g., "+10" to add page 10)
    - Exclusions: Use "-page" to exclude specific pages (e.g., "-3" to exclude page 3)

Examples:
    "1_10"              - Pages 1 through 10
    "1_10+15+20"        - Pages 1-10, plus pages 15 and 20
    "1_20-5-10"         - Pages 1-20, excluding pages 5 and 10
    "1_10+15-3"         - Pages 1-10 and 15, excluding page 3
"""

import argparse
import re
from pdfrw import PdfReader, PdfWriter


class Rangex:
    """
    A class to parse and evaluate page range specifications.
    
    Supports three types of page specifications:
    - Ranges: "start_end" (inclusive)
    - Additions: "+page" (add specific page)
    - Exclusions: "-page" (exclude specific page)
    """

    def __init__(self, s: str):
        """
        Initialize Rangex with a range specification string.
        
        Args:
            s: Range specification string (e.g., "1_10+15-3")
        """
        self.ranges, self.adds, self.exclude = Rangex.__parse(s)

    def includes(self, x: int) -> bool:
        """
        Check if a page number is included in the range specification.
        
        Args:
            x: Page number to check (1-indexed)
            
        Returns:
            True if the page should be included, False otherwise
        """
        if x in self.exclude:
            return False
        if x in self.adds:
            return True
        for interval in self.ranges:
            if x in interval:
                return True
        return False

    def __contains__(self, item: int) -> bool:
        """Support 'in' operator for Rangex objects."""
        return self.includes(item)

    @classmethod
    def __parse(cls, s: str):
        """
        Parse a range specification string into ranges, additions, and exclusions.
        
        Args:
            s: Range specification string
            
        Returns:
            Tuple of (ranges, additions, exclusions)
        """
        ranges = re.findall(r"(\d+)_(\d+)", s)
        adds = re.findall(r"\+(\d+)", s)
        exclude = re.findall(r"-(\d+)", s)

        ranges = [range(int(x[0]), int(x[1]) + 1) for x in ranges]
        adds = [int(x) for x in adds]
        exclude = [int(x) for x in exclude]

        return ranges, adds, exclude


def main():
    """Main function to handle command-line arguments and extract PDF pages."""
    parser = argparse.ArgumentParser(
        description="Extract specific pages from a PDF file based on a flexible range specification.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Range Specification Format:
  Ranges:      Use "start_end" to specify inclusive ranges
               Example: "1_10" selects pages 1 through 10
  
  Additions:   Use "+page" to add specific pages
               Example: "+15" adds page 15
  
  Exclusions:  Use "-page" to exclude specific pages
               Example: "-3" excludes page 3

Examples:
  %(prog)s input.pdf "1_10"
               Extract pages 1 through 10
  
  %(prog)s input.pdf "1_10+15+20"
               Extract pages 1-10, plus pages 15 and 20
  
  %(prog)s input.pdf "1_20-5-10"
               Extract pages 1-20, excluding pages 5 and 10
  
  %(prog)s input.pdf "1_10+15-3"
               Extract pages 1-10 and 15, excluding page 3

Note: Pages are numbered starting from 1. The output file will overwrite
      the input file with the extracted pages.
        """
    )
    
    parser.add_argument(
        "input_file",
        help="Path to the input PDF file"
    )
    
    parser.add_argument(
        "range_spec",
        help="Range specification string (e.g., '1_10+15-3')"
    )
    
    args = parser.parse_args()
    
    try:
        rangex = Rangex(args.range_spec)
        
        pages = PdfReader(args.input_file).pages
        out_writer = PdfWriter(args.input_file)
        
        for i in range(len(pages)):
            if rangex.includes(i + 1):
                out_writer.addpage(pages[i])
        
        out_writer.write()
        print(f"Successfully extracted pages from {args.input_file}")
        
    except Exception as e:
        parser.error(f"Error processing PDF: {str(e)}")


if __name__ == "__main__":
    main()
