"""Image processing: the pictures in the books.

hires            swap low-res pictures for the same drawings in high-res page scans (registration, cut-out, fill, …)
lowres           improve small web JPEGs that have no high-res source (JPEG clean-up, enlarging, white paper, sharpening)
cutout           cut drawings out of their white paper (transparent PNG)
html             the XHTML for a picture (<img>, or line art as a theme-coloured SVG mask)
upscale          Real-ESRGAN super-resolution (unused)
extract_figures  find the figures in scanned book pages (OCR projects)
cut_figures      cut those figures out
"""
