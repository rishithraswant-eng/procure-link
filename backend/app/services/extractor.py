import fitz  # PyMuPDF
import logging
from typing import Tuple

logger = logging.getLogger("procurelink.extractor")

def calculate_quality_score(text: str) -> float:
    """
    Computes a document text quality score between 0.0 and 1.0.
    Checks character length, printable ASCII / word density.
    """
    if not text or len(text.strip()) == 0:
        return 0.0
    
    clean_text = text.strip()
    words = clean_text.split()
    if len(words) < 20:
        return 0.3
        
    alpha_chars = sum(c.isalpha() or c.isnumeric() or c.isspace() for c in clean_text)
    ratio = alpha_chars / len(clean_text)
    
    # Scale quality score based on word count and clean character ratio
    quality = min(1.0, ratio * 0.9 + min(1.0, len(words) / 200) * 0.1)
    return round(quality, 4)

def extract_text_from_pdf(pdf_bytes: bytes) -> Tuple[str, str, float]:
    """
    Extracts text from PDF bytes.
    Primary: PyMuPDF fitz
    Fallback: Tesseract OCR (if PyMuPDF quality score < 0.7)
    Returns: (extracted_text, method_used, quality_score)
    """
    extracted_text = ""
    method_used = "PYMUPDF"
    
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for page in doc:
            extracted_text += page.get_text("text") + "\n"
        doc.close()
    except Exception as e:
        logger.warning(f"PyMuPDF extraction error: {e}")
        extracted_text = ""
        
    quality_score = calculate_quality_score(extracted_text)
    logger.info(f"PyMuPDF extraction completed with quality score: {quality_score}")
    
    if quality_score < 0.7:
        logger.info("Quality score < 0.7. Attempting Tesseract OCR fallback...")
        ocr_text = ""
        try:
            import pytesseract
            from pdfplumber import open as open_pdf
            import io
            
            with open_pdf(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    # Try text extraction from pdfplumber first
                    page_text = page.extract_text() or ""
                    if not page_text:
                        # Attempt image OCR via pytesseract
                        im = page.to_image(resolution=150).original
                        page_text = pytesseract.image_to_string(im)
                    ocr_text += page_text + "\n"
                    
            ocr_quality = calculate_quality_score(ocr_text)
            if ocr_quality > quality_score:
                extracted_text = ocr_text
                quality_score = ocr_quality
                method_used = "TESSERACT_OCR"
        except Exception as ocr_err:
            logger.warning(f"Tesseract OCR fallback failed or not installed: {ocr_err}")
            
    return extracted_text, method_used, quality_score
