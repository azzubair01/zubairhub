import shutil
import cv2
import pytesseract


CONFIG_MAP: dict[str, str] = {
    "Auto segmentation + OSD": "--psm 1",
    "Auto segmentation + OCR": "--psm 3",
    "Single Column Multi-size Text": "--psm 4",
    "Vertical Text": "--psm 5",
    "Text Block": "--psm 6",
    "Single Line": "--psm 7",
    "Single Word": "--psm 8",
    "Single Word in Circle": "--psm 9",
    "Single Character": "--psm 10",
    "Sparse Text": "--psm 11",
    "Sparse Text + OSD": "--psm 12",
    "Raw Line": "--psm 13",
}


def is_tesseract_available() -> bool:
    """Check whether the tesseract binary is available on PATH."""
    return shutil.which("tesseract") is not None


class OCRExtractor:
    def __init__(self, lang: str = "eng"):
        """
        Initializes the OCR Processor.
        :param lang: Language code(s) for OCR (default is 'eng').
        """
        self.lang = lang or "eng"

    def preprocess_image(self, image_path: str):
        """Preprocess image to enhance OCR accuracy."""
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read image at {image_path}")
        _, thresh = cv2.threshold(image, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh

    def extract_text(self, image_path: str, config: str = "Auto segmentation + OCR") -> str:
        """Extracts text from an image using Tesseract OCR."""
        image = self.preprocess_image(image_path)
        psm_flag = CONFIG_MAP.get(config, "--psm 3")
        return pytesseract.image_to_string(image, lang=self.lang, config=psm_flag)
