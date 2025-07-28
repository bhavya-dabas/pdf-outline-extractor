"""
Utility functions for PDF processing
"""

import re
import logging
from typing import Dict, Any

def setup_logging():
    """Configure logging for the application."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )

def clean_text(text: str) -> str:
    """Clean and normalize extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Remove common artifacts
    text = re.sub(r'^\d+\s*$', '', text)  # Pure numbers
    text = re.sub(r'^[^\w\s]*$', '', text)  # Only punctuation
    
    # Handle common encoding issues
    replacements = {
        '\uf0b7': '•',  # Bullet point
        '\u2019': "'",  # Right single quotation mark
        '\u201c': '"',  # Left double quotation mark
        '\u201d': '"',  # Right double quotation mark
        '\u2013': '-',  # En dash  
        '\u2014': '-',  # Em dash
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    return text

def is_likely_heading(line: Dict[str, Any], base_font_size: float) -> bool:
    """Apply heuristics to determine if line is likely a heading."""
    
    text = line['text']
    font_size = line['font_size']
    
    # Basic filters
    if len(text) < 3 or len(text) > 200:
        return False
    
    # Font size threshold
    if font_size < base_font_size * 1.05:
        return False
    
    # Skip pure numbers, dates, URLs
    if re.match(r'^\d+$', text) or re.match(r'^\d{1,2}[/-]\d{1,2}[/-]\d{2,4}$', text):
        return False
    
    if 'http' in text.lower() or '@' in text:
        return False
    
    # Positive indicators
    positive_score = 0
    
    # Structural indicators
    if text.istitle():
        positive_score += 2
    
    if line.get('is_bold', False):
        positive_score += 2
        
    if re.match(r'^\d+\.?\s+', text):  # Numbered heading
        positive_score += 2
    
    if text.isupper() and len(text) < 50:  # All caps (short)
        positive_score += 1
    
    # Common heading patterns
    heading_patterns = [
        r'^(chapter|section|part|appendix)\s+\d+',
        r'^\d+\.\d+',  # 1.1, 2.3, etc.
        r'^[IVX]+\.',  # Roman numerals
        r'(introduction|conclusion|summary|overview|background)$'
    ]
    
    for pattern in heading_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            positive_score += 2
            break
    
    return positive_score >= 2

def normalize_font_size(size: float, page_height: float = 792) -> float:
    """Normalize font size relative to page dimensions."""
    return min(size / (page_height * 0.05), 3.0)  # Cap at 3x normal

def validate_json_output(result: Dict[str, Any]) -> bool:
    """Validate that output matches required JSON schema."""
    
    if not isinstance(result, dict):
        raise ValueError("Output must be a dictionary")
    
    if 'title' not in result or 'outline' not in result:
        raise ValueError("Output must contain 'title' and 'outline' fields")
    
    if not isinstance(result['title'], str):
        raise ValueError("Title must be a string")
    
    if not isinstance(result['outline'], list):
        raise ValueError("Outline must be a list")
    
    # Validate outline entries
    for i, entry in enumerate(result['outline']):
        if not isinstance(entry, dict):
            raise ValueError(f"Outline entry {i} must be a dictionary")
        
        required_fields = ['level', 'text', 'page']
        for field in required_fields:
            if field not in entry:
                raise ValueError(f"Outline entry {i} missing required field: {field}")
        
        if entry['level'] not in ['H1', 'H2', 'H3']:
            raise ValueError(f"Invalid heading level: {entry['level']}")
        
        if not isinstance(entry['text'], str):
            raise ValueError(f"Outline entry {i} text must be string")
        
        # FIXED: Allow page 0 and above (0-based indexing)
        if not isinstance(entry['page'], int) or entry['page'] < 0:
            raise ValueError(f"Outline entry {i} page must be non-negative integer")
    
    return True
