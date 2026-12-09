"""
PDF helper functions.
There is no window code in this file, so these functions are easy to test and reuse.
"""

import os

from fpdf import FPDF
from PIL import Image
from pypdf import PdfReader, PdfWriter


def _open(path):
    """Open a PDF for reading and refuse password-protected files."""
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError(f"'{os.path.basename(path)}' is password protected. Remove the password first.")
    return reader


def _check_output(output, inputs):
    """Stop the user from saving over a file we are still reading."""
    same = {os.path.normcase(os.path.abspath(p)) for p in inputs}
    if os.path.normcase(os.path.abspath(output)) in same:
        raise ValueError("Save the result under a new name, not over the original file.")


def parse_pages(text, total):
    """Turn '1-3, 5, 8-10' into [0, 1, 2, 4, 7, 8, 9] (0-based). Empty text means all pages."""
    text = text.strip()
    if not text:
        return list(range(total))

    pages = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part:
                start, end = part.split("-")
                start, end = int(start), int(end)
                if start > end:
                    raise ValueError
                numbers = range(start, end + 1)
            else:
                numbers = [int(part)]
        except ValueError:
            raise ValueError(f"'{part}' is not a valid page or range. Use a format like 1-3, 5, 8-10.")

        for n in numbers:
            if n < 1 or n > total:
                raise ValueError(f"Page {n} does not exist. This PDF has {total} pages.")
            pages.append(n - 1)
    return pages


def merge_pdfs(paths, output):
    """Join several PDFs, in the given order, into one file."""
    if len(paths) < 2:
        raise ValueError("Add at least 2 PDF files to merge.")
    _check_output(output, paths)

    writer = PdfWriter()
    for path in paths:
        for page in _open(path).pages:
            writer.add_page(page)
    with open(output, "wb") as f:
        writer.write(f)
    return len(writer.pages)


def keep_pages(path, pages_text, output):
    """Save a new PDF with only the chosen pages, in the order typed."""
    _check_output(output, [path])
    reader = _open(path)
    chosen = parse_pages(pages_text, len(reader.pages))
    if not chosen:
        raise ValueError("No pages selected.")

    writer = PdfWriter()
    for i in chosen:
        writer.add_page(reader.pages[i])
    with open(output, "wb") as f:
        writer.write(f)
    return len(chosen)


def delete_pages(path, pages_text, output):
    """Save a new PDF without the chosen pages."""
    _check_output(output, [path])
    reader = _open(path)
    total = len(reader.pages)
    remove = set(parse_pages(pages_text, total))
    if len(remove) == total:
        raise ValueError("That would delete every page.")

    writer = PdfWriter()
    for i in range(total):
        if i not in remove:
            writer.add_page(reader.pages[i])
    with open(output, "wb") as f:
        writer.write(f)
    return total - len(remove)


def rotate_pages(path, pages_text, angle, output):
    """Rotate the chosen pages (or all pages if none are typed) by 90, 180 or 270 degrees."""
    _check_output(output, [path])
    reader = _open(path)
    chosen = set(parse_pages(pages_text, len(reader.pages)))

    writer = PdfWriter()
    for i, page in enumerate(reader.pages):
        new_page = writer.add_page(page)
        if i in chosen:
            new_page.rotate(int(angle))
    with open(output, "wb") as f:
        writer.write(f)
    return len(chosen)


def images_to_pdf(paths, output):
    """Make a PDF with one image per page."""
    if not paths:
        raise ValueError("Add at least 1 image.")

    images = []
    for path in paths:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            # Put transparent images on a white background instead of black
            img = img.convert("RGBA")
            background = Image.new("RGB", img.size, "white")
            background.paste(img, mask=img.split()[-1])
            img = background
        else:
            img = img.convert("RGB")
        images.append(img)

    images[0].save(output, "PDF", save_all=True, append_images=images[1:])
    return len(images)


def text_to_pdf(text, output, font_size=12):
    """Make a simple PDF from typed text."""
    if not text.strip():
        raise ValueError("Type some text first.")

    # The built-in font only supports Latin characters, so others become '?'
    safe_text = text.encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=font_size)
    pdf.multi_cell(0, font_size * 0.5, safe_text)
    pdf.output(output)


# ---------- File sizes, searching and compression ----------

# 1 KB = 1024 bytes, 1 MB = 1024 KB (the same way Windows shows sizes)
SIZE_UNITS = {"Bytes": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3}


def format_size(num_bytes):
    """Show a size in both KB and MB, for example '512.0 KB (0.50 MB)'."""
    kb = num_bytes / 1024
    mb = kb / 1024
    return f"{kb:,.1f} KB ({mb:,.2f} MB)"


def convert_size(value, from_unit, to_unit):
    """Convert between Bytes, KB, MB and GB."""
    return value * SIZE_UNITS[from_unit] / SIZE_UNITS[to_unit]


def find_pdfs(folder, name_part="", limit=300):
    """Search a folder (and the folders inside it) for PDFs whose name contains name_part."""
    name_part = name_part.strip().lower()
    found = []
    for root, _dirs, files in os.walk(folder):
        for name in files:
            if name.lower().endswith(".pdf") and name_part in name.lower():
                path = os.path.join(root, name)
                try:
                    found.append((path, os.path.getsize(path)))
                except OSError:
                    continue
                if len(found) >= limit:
                    return found
    return found


def compress_pdf(path, output, quality=50):
    """
    Try to make a PDF smaller by recompressing its images (quality 1-95, lower = smaller)
    and tidying its content. Returns (size before, size after) in bytes.
    PDFs that are mostly text have little to gain.
    """
    _check_output(output, [path])
    reader = _open(path)

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    for page in writer.pages:
        try:
            for image in page.images:
                try:
                    image.replace(image.image, quality=quality)
                except Exception:
                    pass  # skip images that cannot be recompressed
        except Exception:
            pass
        try:
            page.compress_content_streams()
        except Exception:
            pass

    if hasattr(writer, "compress_identical_objects"):
        writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)

    with open(output, "wb") as f:
        writer.write(f)
    return os.path.getsize(path), os.path.getsize(output)
