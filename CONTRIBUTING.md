# Contributing to PaperPrep

You can help by testing a paper, reporting a confusing screen, correcting instructions or submitting a code change.

## Report a problem

Search [existing issues](https://github.com/IceJocker/PaperPrep/issues) first. Then [report a bug](https://github.com/IceJocker/PaperPrep/issues/new?template=bug.yml) or [suggest a feature](https://github.com/IceJocker/PaperPrep/issues/new?template=feature.yml).

For import problems, give a **fictional example** with the same layout. Include the expected count, subject and answer. For example:

```text
Section: Mathematics
1. What is 8 + 5?
A) 12
B) 13
C) 14
Answer: B
```

Expected: one Mathematics question with three options and B marked correct.

Keep personal documents, copyrighted papers you cannot share, credentials, profile backups, signing keys and unredacted screenshots out of issues and pull requests.

## Make a change

1. Fork the repository. Clone your fork and create a branch from `main`.
2. On Windows with Python 3.12 x64, open PowerShell in the project folder:

   ```powershell
   git switch -c fix/answer-key-spacing
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app.py
   ```

3. Open `http://127.0.0.1:5055/` in a separate test browser profile. Close the desktop edition first because it uses the same port.
4. Keep changes focused. For a parser fix, include a small regression example in `test_papers.py`. For a visual change, show before and after at desktop and phone widths.
5. Run relevant tests using the virtual environment:

   ```powershell
   .\.venv\Scripts\python.exe -m unittest -v
   .\.venv\Scripts\python.exe -m pip install playwright
   .\.venv\Scripts\python.exe browser_checks.py
   ```

   Browser checks need Chrome. For packaging changes follow the [build guide](docs/GUIDE.md#building-the-packages-on-windows). Test the rebuilt package. For Android, distinguish physical-device results from simulated tests.

6. Push to your fork and open a pull request against `main`. Explain the problem, describe your change and list what you tested. Submit source files only; `gh-pages` is generated.

## Where to start

| Area | Files |
| --- | --- |
| Question parsing and subjects | `papers.py`, `passages.py`, `subjects.py`, `cbt_pdf.py` |
| Exam and analytics | `app.js`, `dashboard.js`, `style.css`, `dashboard.css` |
| Profiles and backups | `accounts.js` |
| Windows | `desktop.py`, `PaperPrepWindow.cs`, `packaging_tools.py` |
| Mobile and web readers | `android/`, `build_android.py`, `build_pages.py` |

See the [contributors list](https://github.com/IceJocker/PaperPrep/graphs/contributors) and [project credits](CREDITS.md).
