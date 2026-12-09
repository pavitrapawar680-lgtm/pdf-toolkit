"""
PDF Toolkit - a small desktop app to merge, edit and create PDFs.
Run with:  python main.py
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pdf_tools

PDF_TYPES = [("PDF files", "*.pdf")]
IMAGE_TYPES = [("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")]


def save_as():
    """Ask where to save the result. Returns '' if the user cancels."""
    return filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=PDF_TYPES)


def run(action):
    """Run an action and show the result, or the error, in a message box."""
    try:
        message = action()
        if message:
            messagebox.showinfo("Done", message)
    except Exception as error:
        messagebox.showerror("Problem", str(error))


class FileList(ttk.Frame):
    """A list of files with Add, Remove, Up and Down buttons."""

    def __init__(self, parent, filetypes):
        super().__init__(parent)
        self.filetypes = filetypes
        self.box = tk.Listbox(self, selectmode=tk.SINGLE, height=10)
        self.box.grid(row=0, column=0, rowspan=5, sticky="nsew", padx=(0, 8))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        ttk.Button(self, text="Add files", command=self.add).grid(row=0, column=1, sticky="ew")
        ttk.Button(self, text="Remove", command=self.remove).grid(row=1, column=1, sticky="ew")
        ttk.Button(self, text="Move up", command=lambda: self.move(-1)).grid(row=2, column=1, sticky="ew")
        ttk.Button(self, text="Move down", command=lambda: self.move(1)).grid(row=3, column=1, sticky="ew")

    def add(self):
        for path in filedialog.askopenfilenames(filetypes=self.filetypes):
            self.box.insert(tk.END, path)

    def remove(self):
        selected = self.box.curselection()
        if selected:
            self.box.delete(selected[0])

    def move(self, step):
        selected = self.box.curselection()
        if not selected:
            return
        i = selected[0]
        j = i + step
        if 0 <= j < self.box.size():
            text = self.box.get(i)
            self.box.delete(i)
            self.box.insert(j, text)
            self.box.selection_set(j)

    def paths(self):
        return list(self.box.get(0, tk.END))


def build_merge_tab(tab):
    ttk.Label(tab, text="Add PDFs, order them, then merge.").pack(anchor="w", padx=10, pady=(10, 0))
    files = FileList(tab, PDF_TYPES)
    files.pack(fill="both", expand=True, padx=10, pady=10)

    def merge():
        if len(files.paths()) < 2:
            raise ValueError("Add at least 2 PDF files to merge.")
        out = save_as()
        if not out:
            return None
        count = pdf_tools.merge_pdfs(files.paths(), out)
        return f"Saved {os.path.basename(out)} with {count} pages."

    ttk.Button(tab, text="Merge PDFs", command=lambda: run(merge)).pack(pady=(0, 10))


def build_edit_tab(tab):
    path = tk.StringVar()
    pages = tk.StringVar()
    angle = tk.StringVar(value="90")

    def choose():
        chosen = filedialog.askopenfilename(filetypes=PDF_TYPES)
        if chosen:
            path.set(chosen)

    row = ttk.Frame(tab)
    row.pack(fill="x", padx=10, pady=10)
    ttk.Entry(row, textvariable=path, state="readonly").pack(side="left", fill="x", expand=True)
    ttk.Button(row, text="Choose PDF", command=choose).pack(side="left", padx=(8, 0))

    ttk.Label(tab, text="Pages (example: 1-3, 5, 8-10)").pack(anchor="w", padx=10)
    ttk.Entry(tab, textvariable=pages).pack(fill="x", padx=10, pady=(0, 10))

    def edit(func, needs_pages):
        def action():
            if not path.get():
                raise ValueError("Choose a PDF first.")
            if needs_pages and not pages.get().strip():
                raise ValueError("Type the page numbers first.")
            out = save_as()
            if not out:
                return None
            func(path.get(), pages.get(), out)
            return f"Saved {os.path.basename(out)}"
        run(action)

    ttk.Button(tab, text="Keep only these pages",
               command=lambda: edit(pdf_tools.keep_pages, True)).pack(fill="x", padx=10, pady=2)
    ttk.Button(tab, text="Delete these pages",
               command=lambda: edit(pdf_tools.delete_pages, True)).pack(fill="x", padx=10, pady=2)

    rotate_row = ttk.Frame(tab)
    rotate_row.pack(fill="x", padx=10, pady=(10, 0))
    ttk.Label(rotate_row, text="Rotate by").pack(side="left")
    ttk.Combobox(rotate_row, textvariable=angle, values=["90", "180", "270"],
                 width=5, state="readonly").pack(side="left", padx=6)
    ttk.Button(rotate_row, text="Rotate (empty pages box = all pages)",
               command=lambda: edit(lambda p, pg, out: pdf_tools.rotate_pages(p, pg, angle.get(), out),
                                    False)).pack(side="left")


def build_images_tab(tab):
    ttk.Label(tab, text="Add images, order them, then make a PDF (one image per page).").pack(
        anchor="w", padx=10, pady=(10, 0))
    files = FileList(tab, IMAGE_TYPES)
    files.pack(fill="both", expand=True, padx=10, pady=10)

    def make():
        if not files.paths():
            raise ValueError("Add at least 1 image.")
        out = save_as()
        if not out:
            return None
        count = pdf_tools.images_to_pdf(files.paths(), out)
        return f"Saved {os.path.basename(out)} with {count} pages."

    ttk.Button(tab, text="Make PDF", command=lambda: run(make)).pack(pady=(0, 10))


def build_text_tab(tab):
    ttk.Label(tab, text="Type or paste text, then make a PDF.").pack(anchor="w", padx=10, pady=(10, 0))
    box = tk.Text(tab, height=12, wrap="word")
    box.pack(fill="both", expand=True, padx=10, pady=10)

    def make():
        text = box.get("1.0", tk.END)
        if not text.strip():
            raise ValueError("Type some text first.")
        out = save_as()
        if not out:
            return None
        pdf_tools.text_to_pdf(text, out)
        return f"Saved {os.path.basename(out)}"

    ttk.Button(tab, text="Make PDF", command=lambda: run(make)).pack(pady=(0, 10))


def build_find_tab(tab):
    folder = tk.StringVar()
    name = tk.StringVar()
    result_paths = []  # same order as the list box

    def choose():
        chosen = filedialog.askdirectory()
        if chosen:
            folder.set(chosen)

    row = ttk.Frame(tab)
    row.pack(fill="x", padx=10, pady=(10, 4))
    ttk.Entry(row, textvariable=folder, state="readonly").pack(side="left", fill="x", expand=True)
    ttk.Button(row, text="Choose folder", command=choose).pack(side="left", padx=(8, 0))

    ttk.Label(tab, text="Part of the file name (leave empty to list every PDF)").pack(anchor="w", padx=10)
    row2 = ttk.Frame(tab)
    row2.pack(fill="x", padx=10, pady=4)
    entry = ttk.Entry(row2, textvariable=name)
    entry.pack(side="left", fill="x", expand=True)
    search_button = ttk.Button(row2, text="Search")
    search_button.pack(side="left", padx=(8, 0))

    status = ttk.Label(tab, text="")
    status.pack(anchor="w", padx=10)
    box = tk.Listbox(tab, height=10)
    box.pack(fill="both", expand=True, padx=10, pady=6)

    def search():
        if not folder.get():
            raise ValueError("Choose a folder to search first.")
        status.config(text="Searching...")
        tab.update_idletasks()
        result_paths.clear()
        box.delete(0, tk.END)

        found = pdf_tools.find_pdfs(folder.get(), name.get())
        found.sort(key=lambda item: item[1], reverse=True)  # biggest first
        for path, size in found:
            result_paths.append(path)
            box.insert(tk.END, f"{os.path.basename(path)}  -  {pdf_tools.format_size(size)}")

        note = " (showing the first 300)" if len(found) >= 300 else ""
        status.config(text=f"{len(found)} PDF(s) found, biggest first{note}")
        return None

    def open_location():
        selected = box.curselection()
        if not selected:
            raise ValueError("Select a file in the list first.")
        path = result_paths[selected[0]]
        if hasattr(os, "startfile"):
            os.startfile(os.path.dirname(path))
        else:
            raise ValueError(f"The file is here:\n{path}")

    search_button.config(command=lambda: run(search))
    entry.bind("<Return>", lambda event: run(search))
    ttk.Button(tab, text="Open folder of selected file",
               command=lambda: run(open_location)).pack(pady=(0, 10))


def build_size_tab(tab):
    path = tk.StringVar()
    level = tk.StringVar(value="Medium")
    levels = {"Strong (smallest file)": 30, "Medium": 50, "Light (best quality)": 75}

    ttk.Label(tab, text="Make a PDF smaller").pack(anchor="w", padx=10, pady=(10, 0))
    row = ttk.Frame(tab)
    row.pack(fill="x", padx=10, pady=4)
    ttk.Entry(row, textvariable=path, state="readonly").pack(side="left", fill="x", expand=True)

    size_label = ttk.Label(tab, text="No file chosen")

    def choose():
        chosen = filedialog.askopenfilename(filetypes=PDF_TYPES)
        if chosen:
            path.set(chosen)
            size_label.config(text="Size: " + pdf_tools.format_size(os.path.getsize(chosen)))

    ttk.Button(row, text="Choose PDF", command=choose).pack(side="left", padx=(8, 0))
    size_label.pack(anchor="w", padx=10)

    row2 = ttk.Frame(tab)
    row2.pack(fill="x", padx=10, pady=4)
    ttk.Label(row2, text="Compression").pack(side="left")
    ttk.Combobox(row2, textvariable=level, values=list(levels), width=22,
                 state="readonly").pack(side="left", padx=6)

    def compress():
        if not path.get():
            raise ValueError("Choose a PDF first.")
        out = save_as()
        if not out:
            return None
        before, after = pdf_tools.compress_pdf(path.get(), out, levels[level.get()])
        text = (f"Before: {pdf_tools.format_size(before)}\n"
                f"After:  {pdf_tools.format_size(after)}")
        if after >= before:
            text += "\n\nThe file did not get smaller. PDFs that are mostly text have little to compress."
        return text

    ttk.Button(tab, text="Compress PDF", command=lambda: run(compress)).pack(pady=6)

    # ----- size converter -----
    ttk.Separator(tab).pack(fill="x", padx=10, pady=8)
    ttk.Label(tab, text="Size converter").pack(anchor="w", padx=10)

    value = tk.StringVar(value="1")
    from_unit = tk.StringVar(value="MB")
    to_unit = tk.StringVar(value="KB")
    answer = tk.StringVar()

    def update(*_):
        try:
            number = float(value.get())
            converted = pdf_tools.convert_size(number, from_unit.get(), to_unit.get())
            answer.set(f"{number:g} {from_unit.get()} = {converted:,.2f} {to_unit.get()}")
        except ValueError:
            answer.set("Type a number")

    units = list(pdf_tools.SIZE_UNITS)
    row3 = ttk.Frame(tab)
    row3.pack(fill="x", padx=10, pady=4)
    ttk.Entry(row3, textvariable=value, width=10).pack(side="left")
    ttk.Combobox(row3, textvariable=from_unit, values=units, width=7,
                 state="readonly").pack(side="left", padx=6)
    ttk.Label(row3, text="to").pack(side="left")
    ttk.Combobox(row3, textvariable=to_unit, values=units, width=7,
                 state="readonly").pack(side="left", padx=6)

    for var in (value, from_unit, to_unit):
        var.trace_add("write", update)
    update()
    ttk.Label(tab, textvariable=answer, font=("Arial", 11, "bold")).pack(anchor="w", padx=10)


def main():
    root = tk.Tk()
    root.title("PDF Toolkit")
    root.geometry("660x540")

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=8, pady=8)

    tabs = [
        ("Merge", build_merge_tab),
        ("Edit pages", build_edit_tab),
        ("Images to PDF", build_images_tab),
        ("Text to PDF", build_text_tab),
        ("Find PDFs", build_find_tab),
        ("Size tools", build_size_tab),
    ]
    for title, builder in tabs:
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=title)
        builder(tab)

    root.mainloop()


if __name__ == "__main__":
    main()
