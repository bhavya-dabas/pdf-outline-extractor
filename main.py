#!/usr/bin/env python3
"""
Adobe Hackathon Round 1A - PDF Outline Extractor
Author: Senior Software Engineer
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from typing import List, Dict, Any

from extractor import PDFExtractor
from utils import validate_json_output, setup_logging

def process_pdf(input_path: str, output_path: str) -> Dict[str, Any]:
    """Process a single PDF and extract outline."""
    try:
        start_time = time.time()
        
        # Initialize extractor
        extractor = PDFExtractor()
        
        # Extract outline
        result = extractor.extract_outline(input_path)
        
        # Validate output format  
        validate_json_output(result)
        
        # Save to output file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        processing_time = time.time() - start_time
        logging.info(f"Processed {input_path} in {processing_time:.2f}s")
        
        return result
        
    except Exception as e:
        logging.error(f"Error processing {input_path}: {str(e)}")
        # Return empty structure on error
        return {"title": "", "outline": []}

def main():
    """Main entry point for Docker container."""
    setup_logging()
    
    input_dir = "/app/input"
    output_dir = "/app/output"
    
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Process all PDFs in input directory
    pdf_files = list(Path(input_dir).glob("*.pdf"))
    
    if not pdf_files:
        logging.warning("No PDF files found in input directory")
        return
    
    logging.info(f"Found {len(pdf_files)} PDF files to process")
    
    for pdf_file in pdf_files:
        output_file = Path(output_dir) / f"{pdf_file.stem}.json"
        logging.info(f"Processing: {pdf_file.name}")
        
        result = process_pdf(str(pdf_file), str(output_file))
        
        logging.info(f"✓ Generated: {output_file.name}")

if __name__ == "__main__":
    main()
