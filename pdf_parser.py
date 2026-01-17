import os
from pathlib import Path
from typing import Dict, Any, List

from .logger import setup_logger
from .file_utils import ensure_dir


class PDFParser:
    """
    Parse PDF files into Markdown using Docling.
    """

    def __init__(self, logger=None, metrics=None, do_ocr: bool = False, do_table_structure: bool = True):
        self.logger = logger or setup_logger("pdf_parser")
        self.metrics = metrics
        self._converter = self._build_converter(
            do_ocr=do_ocr,
            do_table_structure=do_table_structure,
        )

    def _build_converter(self, do_ocr: bool, do_table_structure: bool):
        try:
            from docling.document_converter import DocumentConverter
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions
        except ImportError as exc:
            raise ImportError(
                "docling is required for PDFParser. Install it with: pip install docling"
            ) from exc

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = do_ocr
        pipeline_options.do_table_structure = do_table_structure

        return DocumentConverter(
            allowed_formats=[InputFormat.PDF],
            pipeline_options=pipeline_options,
        )

    def parse_to_markdown(self, pdf_path: str, batch_size: int = 25) -> Dict[str, Any]:
        """
        Convert a PDF into Markdown and return content + metadata.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        self.logger.info(f"Parsing PDF: {pdf_path}")

        result = self._converter.convert(str(pdf_path))
        doc = result.document

        markdown = doc.export_to_markdown()
        pages_data: List[Dict[str, Any]] = []

        total_pages = len(doc.pages) if hasattr(doc, "pages") else 0
        if total_pages and batch_size > 0:
            self.logger.info(f"Total pages: {total_pages}")

        for idx, (page_no, page) in enumerate(getattr(doc, "pages", {}).items(), start=1):
            if batch_size > 0 and idx % batch_size == 0:
                self.logger.info(f"Parsed {idx}/{total_pages} pages")

            pages_data.append(
                {
                    "page_number": page_no,
                    "dimension": getattr(page, "size", None),
                }
            )

        if self.metrics:
            self.metrics.set_input(items_received=1, input_format="pdf")
            self.metrics.set_output(items_produced=total_pages)

        return {
            "content": markdown,
            "pages": pages_data,
            "metadata": {
                "source": os.path.basename(pdf_path),
                "total_pages": total_pages,
            },
        }

    def save_markdown(self, content: str, output_path: str) -> None:
        output_path = Path(output_path)
        ensure_dir(output_path.parent)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(content)
        self.logger.info(f"Markdown saved: {output_path}")
