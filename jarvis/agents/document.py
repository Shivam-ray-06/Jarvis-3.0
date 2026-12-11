import os


class DocumentAgent:
    """Agent for parsing and extracting text from PDFs and text-based documents."""
    
    def extract_text_from_pdf(self, file_path: str, max_pages: int = 10, max_chars_per_page: int = 1500) -> str:
        """Reads a PDF file and extracts clean text, chunked per page with safety bounds."""
        path = os.path.expanduser(file_path)
        if not os.path.exists(path):
            return f"Error: File not found at '{path}'."

        # Attempt 1: PyMuPDF (fitz)
        try:
            import importlib
            fitz = importlib.import_module("fitz")
            doc = fitz.open(path)
            total_pages = len(doc)
            extracted = []
            
            for i in range(min(total_pages, max_pages)):
                page_text = doc[i].get_text().strip()
                if len(page_text) > max_chars_per_page:
                    page_text = page_text[:max_chars_per_page] + " ...[page truncated]"
                extracted.append(f"--- Page {i+1} ---\n{page_text}")
                
            doc.close()
            summary = f"Extracted {len(extracted)} of {total_pages} total pages from '{os.path.basename(path)}':\n\n"
            return summary + "\n\n".join(extracted)
        except ImportError:
            pass
        except Exception as e:
            return f"Error reading PDF with PyMuPDF: {e}"

        # Attempt 2: pypdf
        try:
            import importlib
            pypdf = importlib.import_module("pypdf")
            reader = pypdf.PdfReader(path)
            total_pages = len(reader.pages)
            extracted = []
            
            for i in range(min(total_pages, max_pages)):
                page = reader.pages[i]
                page_text = (page.extract_text() or "").strip()
                if len(page_text) > max_chars_per_page:
                    page_text = page_text[:max_chars_per_page] + " ...[page truncated]"
                extracted.append(f"--- Page {i+1} ---\n{page_text}")
                
            summary = f"Extracted {len(extracted)} of {total_pages} total pages from '{os.path.basename(path)}':\n\n"
            return summary + "\n\n".join(extracted)
        except ImportError:
            return (
                "Error: Neither 'pypdf' nor 'fitz' (PyMuPDF) is installed.\n"
                "Install with: `pip install pypdf` or `pip install pymupdf`."
            )
        except Exception as e:
            return f"Error reading PDF with pypdf: {e}"
