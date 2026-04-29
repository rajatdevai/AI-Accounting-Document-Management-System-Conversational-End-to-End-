import pytesseract
from PIL import Image
import io
from pdf2image import convert_from_bytes
from typing import List

class OCRService:
    def __init__(self):
        # Tesseract is pre-installed in the Dockerfile
        pass

    async def extract_text_from_file(self, file_bytes: bytes, file_type: str) -> str:
        """
        Orchestrates OCR based on file type.
        Supports PDF, PNG, JPG.
        """
        if "pdf" in file_type:
            return await self._ocr_pdf(file_bytes)
        else:
            return await self._ocr_image(file_bytes)

    async def _ocr_image(self, image_bytes: bytes) -> str:
        """Standard OCR for image files."""
        image = Image.open(io.BytesIO(image_bytes))
        # Optional: Add image preprocessing here (grayscale, thresholding)
        return pytesseract.image_to_string(image)

    async def _ocr_pdf(self, pdf_bytes: bytes) -> str:
        """Converts PDF pages to images and runs OCR on each."""
        images = convert_from_bytes(pdf_bytes)
        full_text = ""
        for image in images:
            text = pytesseract.image_to_string(image)
            full_text += text + "\n"
        return full_text
