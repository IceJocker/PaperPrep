from PyInstaller.utils.hooks import collect_data_files

# The document reader uses the text and pixel APIs, not the optional layout models.
datas=collect_data_files('pymupdf',excludes=['layout/resources/onnx/**','mupdf-devel/**'])
