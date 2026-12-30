# PDF Toolkit

A simple desktop app to create, merge and edit PDF files, with no internet
or online upload needed. Your files stay on your computer.

## Features
- **Merge** several PDFs into one, in the order you choose
- **Edit pages:** keep only chosen pages, delete pages, rotate pages
- **Images to PDF:** one image per page
- **Text to PDF:** type or paste text and save it as a PDF
- **Find PDFs:** search a folder by file name and see each size in KB and MB
- **Size tools:** compress a PDF (image recompression) and convert between Bytes, KB, MB and GB

## How it works
- `pdf_tools.py` holds the PDF logic (pypdf, Pillow, fpdf2). It has no window code, so it is easy to test.
- `main.py` builds the window with Tkinter and calls those functions.
- Page numbers are typed like `1-3, 5, 8-10`.

## Built with
Python, Tkinter, pypdf, Pillow, fpdf2

## How to run
```bash
pip install -r requirements.txt
python main.py
```

## Screenshots
<img width="511" height="419" alt="image" src="https://github.com/user-attachments/assets/002db2d6-1aaa-45e0-ac09-386bee4c8a18" />


## Limitations
- Password-protected PDFs are not supported
- Text to PDF supports Latin characters only (other characters appear as `?`)
- It rearranges and creates pages; it does not edit the text inside an existing page
- Compression works by shrinking images, so mostly-text PDFs may not get much smaller
- Sizes use 1 KB = 1024 bytes, the same way Windows shows them

## Future improvements
- Add page numbers or a watermark
- Compress PDFs
- Drag and drop files
- Preview pages before saving
