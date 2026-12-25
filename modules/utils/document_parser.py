import logging
import pymupdf


class PDFExtractor:
    def __init__(self, file_path):
        self.logger = logging.getLogger(__name__)
        self.file_path = file_path
        self.doc = None
        self.pdf_data = []
        self.df = None
        self.total_pages = 0
        self.open_pdf()

    def open_pdf(self):
        if isinstance(self.file_path, (bytes, bytearray)):
            self.doc = pymupdf.open(stream=self.file_path, filetype="pdf")
            self.logger.info(f"Reading PDF stream with {len(self.doc)} pages")
        else:
            self.doc = pymupdf.open(self.file_path)
            self.logger.info(f"Reading {self.file_path} with {len(self.doc)} pages")
        self.total_pages = len(self.doc)

    def extract_text(self, page_no: int) -> dict:
        if not self.doc:
            raise ValueError("PDF document is not opened.")
        page_idx = page_no - 1
        if page_idx < 0 or page_idx >= self.total_pages:
            raise ValueError("Invalid page number.")

        extracted_dict = {
            "page_no": page_idx,
            "extracted_text": "",
            "type": "text_extraction",
        }
        page = self.doc[page_idx]
        text = page.get_text()
        if text:
            extracted_dict["extracted_text"] = text
            self.pdf_data.append(extracted_dict)
        return extracted_dict

    def extract_tables(self, page_no: int) -> dict:
        """Extract the first table found on a page (backwards-compatible)."""
        all_tables = self.extract_all_tables(page_no)
        first_table = all_tables[0] if all_tables else None
        extracted_dict = {
            "page_no": page_no - 1,
            "extracted_text": first_table,
            "type": "table_extraction",
        }
        if first_table:
            self.pdf_data.append(extracted_dict)
        return extracted_dict

    def extract_all_tables(self, page_no: int) -> list[list[list[str | None]]]:
        """Extract all tables detected on the given 1-indexed page."""
        if not self.doc:
            raise ValueError("PDF document is not opened.")
        page_idx = page_no - 1
        if page_idx < 0 or page_idx >= self.total_pages:
            raise ValueError("Invalid page number.")

        page = self.doc[page_idx]
        tabs = page.find_tables()
        if tabs and tabs.tables:
            return [tab.extract() for tab in tabs.tables]
        return []

    def close_pdf(self):
        if self.doc:
            self.doc.close()
            self.doc = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_pdf()
