# PaperPrep credits

**Creator and maintainer: [IceJocker](https://github.com/IceJocker)**

[PaperPrep](https://github.com/IceJocker/PaperPrep) · [Contributors](https://github.com/IceJocker/PaperPrep/graphs/contributors) · [How to contribute](CONTRIBUTING.md)

Development included AI-assisted coding, documentation and testing with OpenCode and OpenAI models.

## Components

- **Interface:** [Inter](Inter-LICENSE.txt) and [Lucide](Lucide-LICENSE.txt).
- **Windows:** Python, Flask, Windows Forms, Microsoft WebView2, Pillow, PyInstaller and [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html#license). PyMuPDF is available under AGPL or commercial terms.
- **Document recognition:** Tesseract, tesserocr and [English trained data](OCR-LICENSE.txt), plus striprtf and defusedxml.
- **Subject suggestions on Windows:** ONNX Runtime, Hugging Face Tokenizers and [all-MiniLM-L6-v2](MiniLM-model-card.md) from Xenova ([Apache 2.0](OCR-LICENSE.txt)).
- **Android and web:** Android System WebView, Pyodide, PDF.js, Tesseract.js and the Android SDK.
- **Testing:** Python unittest, Playwright, Chrome and Edge.

See [Python dependencies](requirements.txt) and [bundled reader versions](build_android.py). Third-party components retain their respective licenses.
