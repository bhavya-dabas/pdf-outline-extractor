"""
PDF text extraction and heading detection using pdfminer.six
"""

import re
import statistics
from collections import defaultdict, Counter
from typing import List, Dict, Any, Tuple, Optional

from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextLine, LTTextBox, LTChar, LTPage
import pytesseract
from PIL import Image
import fitz  # PyMuPDF for OCR fallback

from classifier import HeadingClassifier
from utils import clean_text, is_likely_heading, normalize_font_size

class PDFExtractor:
    """Main PDF outline extraction engine."""
    
    def __init__(self):
        self.classifier = HeadingClassifier()
        self.font_stats = {}
        self.page_count = 0
        
    def extract_outline(self, pdf_path: str) -> Dict[str, Any]:
        """Extract structured outline from PDF."""
        
        # Extract text with layout information
        lines = self._extract_text_lines(pdf_path)
        
        if not lines:
            # Fallback to OCR if no text extracted
            lines = self._ocr_fallback(pdf_path)
        
        # Detect document title
        title = self._detect_title(lines)
        
        # Classify headings
        headings = self._classify_headings(lines)
        
        # Assign hierarchy
        outline = self._assign_hierarchy(headings)
        
        return {
            "title": title,
            "outline": outline
        }
    
    def _extract_text_lines(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text lines with font and layout metadata."""
        lines = []
        font_sizes = []
        
        try:
            # Fixed: Start page numbering from 0
            for page_num, page in enumerate(extract_pages(pdf_path), 0):
                self.page_count = page_num + 1  # Track total pages (1-based for count)
                
                for element in page:
                    if isinstance(element, (LTTextBox, LTTextLine)):
                        text = element.get_text().strip()
                        if not text or len(text) < 2:
                            continue
                        
                        # Get font information from first character
                        font_info = self._get_font_info(element)
                        if not font_info:
                            continue
                        
                        font_sizes.append(font_info['size'])
                        
                        line_data = {
                            'text': clean_text(text),
                            'page': page_num,  # Now correctly starts from 0
                            'font_size': font_info['size'],
                            'font_name': font_info['name'],
                            'is_bold': font_info['is_bold'],
                            'is_italic': font_info['is_italic'],
                            'x0': element.x0,
                            'y0': element.y0,
                            'x1': element.x1,
                            'y1': element.y1,
                            'char_count': len(text)
                        }
                        
                        lines.append(line_data)
        
        except Exception as e:
            print(f"Error extracting text: {e}")
            return []
        
        # Calculate font statistics
        if font_sizes:
            self.font_stats = {
                'median': statistics.median(font_sizes),
                'mean': statistics.mean(font_sizes),
                'mode': Counter(font_sizes).most_common(1)[0][0]
            }
        
        return lines
    
    def _get_font_info(self, element) -> Optional[Dict[str, Any]]:
        """Extract font information from text element."""
        try:
            # Get the first character to determine font properties
            for line in element:
                if hasattr(line, '_objs'):
                    for char in line._objs:
                        if isinstance(char, LTChar):
                            return {
                                'size': round(char.height, 1),
                                'name': char.fontname or '',
                                'is_bold': 'bold' in (char.fontname or '').lower() or 'black' in (char.fontname or '').lower(),
                                'is_italic': 'italic' in (char.fontname or '').lower() or 'oblique' in (char.fontname or '').lower()
                            }
            
            # Fallback: estimate from element height
            return {
                'size': round(element.height * 0.7, 1),  # Approximate font size
                'name': '',
                'is_bold': False,
                'is_italic': False
            }
            
        except Exception:
            return None
    
    def _ocr_fallback(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Fallback OCR extraction for scanned PDFs."""
        lines = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(min(doc.page_count, 50)):  # Limit to 50 pages
                page = doc[page_num]
                
                # Check if page has text
                text_content = page.get_text()
                if len(text_content.strip()) > 20:  # Has sufficient text
                    continue
                
                # Convert page to image and OCR
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x resolution
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                # OCR with Tesseract
                ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                
                for i, text in enumerate(ocr_data['text']):
                    if not text.strip():
                        continue
                    
                    confidence = int(ocr_data['conf'][i])
                    if confidence < 30:  # Skip low confidence text
                        continue
                    
                    # Estimate font size from OCR height
                    height = int(ocr_data['height'][i])
                    estimated_font_size = max(8, min(height * 0.75, 72))
                    
                    line_data = {
                        'text': clean_text(text),
                        'page': page_num,  # Fixed: Remove +1, starts from 0
                        'font_size': estimated_font_size,
                        'font_name': '',
                        'is_bold': False,  # OCR can't determine formatting
                        'is_italic': False,
                        'x0': int(ocr_data['left'][i]),
                        'y0': int(ocr_data['top'][i]),
                        'x1': int(ocr_data['left'][i]) + int(ocr_data['width'][i]),
                        'y1': int(ocr_data['top'][i]) + int(ocr_data['height'][i]),
                        'char_count': len(text)
                    }
                    
                    lines.append(line_data)
            
            doc.close()
            
        except Exception as e:
            print(f"OCR fallback failed: {e}")
        
        return lines
    
    def _detect_title(self, lines: List[Dict[str, Any]]) -> str:
        """Detect document title from first page."""
        if not lines:
            return ""
        
        # Fixed: Get first page lines (page 0 instead of page 1)
        first_page_lines = [line for line in lines if line['page'] == 0]
        
        if not first_page_lines:
            return ""
        
        # Sort by vertical position (top to bottom)
        first_page_lines.sort(key=lambda x: -x['y0'])
        
        # Look for title in first few lines
        candidates = []
        
        for line in first_page_lines[:10]:  # Check first 10 lines
            text = line['text']
            
            # Title heuristics
            if (len(text) > 5 and 
                len(text) < 200 and 
                not text.lower().startswith(('page', 'chapter', 'section')) and
                line['font_size'] >= self.font_stats.get('median', 12)):
                
                candidates.append((text, line['font_size'], line['y0']))
        
        if candidates:
            # Pick largest font size from top candidates
            candidates.sort(key=lambda x: (-x[1], -x[2]))
            return candidates[0][0]
        
        # Fallback: use first substantial line
        for line in first_page_lines:
            if len(line['text']) > 10:
                return line['text']
        
        return ""
    
    def _classify_headings(self, lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Classify lines as headings or body text."""
        headings = []
        
        if not self.font_stats:
            return headings
        
        base_font_size = self.font_stats.get('mode', 12)
        
        for line in lines:
            # Apply heading heuristics
            if is_likely_heading(line, base_font_size):
                
                # Use classifier for refined prediction
                features = self._extract_features(line)
                confidence = self.classifier.predict_confidence(features)
                
                if confidence > 0.6:  # Confidence threshold
                    headings.append({
                        'text': line['text'],
                        'page': line['page'],
                        'font_size': line['font_size'],
                        'confidence': confidence,
                        'y_position': line['y0']
                    })
        
        return headings
    
    def _extract_features(self, line: Dict[str, Any]) -> List[float]:
        """Extract features for heading classification."""
        base_size = self.font_stats.get('mode', 12)
        
        return [
            line['font_size'] / base_size,  # Relative font size
            1.0 if line['is_bold'] else 0.0,  # Bold flag
            1.0 if line['is_italic'] else 0.0,  # Italic flag
            len(line['text']) / 100.0,  # Normalized text length
            sum(1 for c in line['text'] if c.isupper()) / max(len(line['text']), 1),  # Capitalization ratio
            1.0 if line['text'].istitle() else 0.0,  # Title case flag
            line['y0'] / 800.0,  # Normalized vertical position
        ]
    
    def _assign_hierarchy(self, headings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Assign H1/H2/H3 levels based on font sizes and structure."""
        if not headings:
            return []
        
        # Sort headings by font size (descending) to determine hierarchy
        font_sizes = sorted(set(h['font_size'] for h in headings), reverse=True)
        
        # Map font sizes to heading levels
        size_to_level = {}
        for i, size in enumerate(font_sizes[:3]):  # Only H1, H2, H3
            size_to_level[size] = f"H{i + 1}"
        
        outline = []
        # Create mapping of headings for sorting
        heading_positions = {i: h for i, h in enumerate(headings)}
        
        for heading in headings:
            level = size_to_level.get(heading['font_size'])
            if level:  # Only include H1-H3
                outline.append({
                    'level': level,
                    'text': heading['text'],
                    'page': heading['page']
                })
        
        # Fixed: Sort by page number first, then by y-position (descending for top-to-bottom)
        outline.sort(key=lambda x: (x['page'], self._get_y_position_for_sorting(x, headings)))
        
        return outline
    
    def _get_y_position_for_sorting(self, outline_item: Dict[str, Any], headings: List[Dict[str, Any]]) -> float:
        """Get y-position for sorting headings on the same page."""
        # Find the corresponding heading with y_position
        for heading in headings:
            if (heading['text'] == outline_item['text'] and 
                heading['page'] == outline_item['page']):
                return -heading.get('y_position', 0)  # Negative for top-to-bottom sort
        return 0
