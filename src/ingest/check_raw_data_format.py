import fitz  # pip install pymupdf
doc = fitz.open("data/raw/tcs_fy26.pdf")
for i in [10, 54, 100, 200, 300]:
    p = doc[i]
    print(i + 1, "text chars:", len(p.get_text()), "images:", len(p.get_images()))