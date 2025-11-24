"""
PDF Merger

This script merges multiple PDF files into a single output PDF file.
The pages from all input files are combined in the order they are specified.

Usage:
    python pdfmerger.py file1.pdf file2.pdf file3.pdf output.pdf
"""

import argparse
from pdfrw import PdfReader, PdfWriter


def main():
    """Main function to handle command-line arguments and merge PDF files."""
    parser = argparse.ArgumentParser(
        description="Merge multiple PDF files into a single output PDF file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s file1.pdf file2.pdf output.pdf
               Merge file1.pdf and file2.pdf into output.pdf
  
  %(prog)s doc1.pdf doc2.pdf doc3.pdf merged.pdf
               Merge three PDF files into merged.pdf
  
  %(prog)s *.pdf combined.pdf
               Merge all PDF files in the current directory into combined.pdf

Note: The pages from all input files are combined in the order they are
      specified on the command line. The last argument is the output file.
      At least two arguments are required (one input file and one output file).
        """
    )
    
    parser.add_argument(
        "files",
        nargs="+",
        metavar="FILE",
        help="PDF files to merge. The last file specified will be used as the output file."
    )
    
    args = parser.parse_args()
    
    if len(args.files) < 2:
        parser.error("At least two files are required: one or more input files and one output file")
    
    # The last file is the output, all others are inputs
    input_files = args.files[:-1]
    output_file = args.files[-1]
    
    try:
        out_writer = PdfWriter(output_file)
        
        for file_path in input_files:
            try:
                pages = PdfReader(file_path).pages
                
                for i in range(len(pages)):
                    out_writer.addpage(pages[i])
                    
                print(f"Added {len(pages)} page(s) from {file_path}")
                
            except Exception as e:
                parser.error(f"Error reading {file_path}: {str(e)}")
        
        out_writer.write()
        print(f"Successfully merged {len(input_files)} file(s) into {output_file}")
        
    except Exception as e:
        parser.error(f"Error writing output file: {str(e)}")


if __name__ == "__main__":
    main()
