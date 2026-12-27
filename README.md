<p align="center">
  <a href="https://icejocker.github.io/PaperPrep/"><img src="docs/paperprep.png" width="100%" alt="PaperPrep by IceJocker — Turn your papers into timed practice tests."></a>
</p>

<p align="center">
  <a href="https://icejocker.github.io/PaperPrep/"><img src="docs/web.svg" width="31%" alt="Open the PaperPrep web app"></a>
  <a href="https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.exe"><img src="docs/windows.svg" width="31%" alt="Download PaperPrep for Windows x64 (.exe)"></a>
  <a href="https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.apk"><img src="docs/android.svg" width="31%" alt="Download PaperPrep for Android (.apk)"></a>
</p>

<p align="center">
  Created by <strong><a href="https://github.com/IceJocker">IceJocker</a></strong><br>
  <a href="https://github.com/IceJocker/PaperPrep/releases/latest">Release notes</a> ·
  <a href="docs/SETUP.md">Installation</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="https://github.com/IceJocker/PaperPrep/issues/new/choose">Report a problem</a>
</p>

**PaperPrep** turns a PDF, Word document, scan or text file into a computer-based practice exam. Set a timer, mark questions for review and see which subjects cost you marks. Retake the same paper to measure improvement.

**Try it in a minute:** [Open PaperPrep](https://icejocker.github.io/PaperPrep/) → **Try sample test** → **Keep defaults** → **Start test**. No account required.

[![Performance dashboard showing eight attempts, a rising accuracy graph and comparison with the previous attempt](docs/screenshots/dashboard.png)](docs/screenshots/dashboard.png)

## Download and install

| Edition | Requirements | Getting started |
| :--- | :--- | :--- |
| [**Web app**](https://icejocker.github.io/PaperPrep/) | Current Chrome or Edge | Open the link. The reader downloads the first time you import a paper. |
| [**Windows EXE**](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.exe) | Windows 10 or 11, x64 · 104 MiB | Double-click `PaperPrep.exe`. Use **F11** during a test and **Esc** to leave fullscreen. |
| [**Android APK**](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.apk) | Android 8+ · 11 MiB | Download the APK, open it in **Files** and tap **Install**. |

<table>
  <tr>
    <td width="180" align="center"><a href="https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.apk"><img src="docs/android-qr.png" width="155" alt="Scan to download the latest PaperPrep APK from GitHub"></a></td>
    <td><strong>Scan to download on Android</strong><br><br>Point your phone camera at the code to download the signed APK directly from GitHub. PaperPrep runs on the phone with the PC switched off.<br><br><a href="docs/SETUP.md#android">Android installation help</a> · <a href="https://github.com/IceJocker/PaperPrep/releases/latest/download/SHA256SUMS.txt">SHA-256 checksums</a></td>
  </tr>
</table>

Windows may show an unknown-publisher warning because the EXE is unsigned. The Android interface was tested in mobile emulation; physical-device testing is still pending. [Installation, updates and troubleshooting →](docs/SETUP.md)

## Screenshots

### 1. Import and check your paper

| Choose a file or drop it into PaperPrep | Set marks, deductions, subjects and timers |
| :---: | :---: |
| [![Upload screen with file formats and the sample test](docs/screenshots/upload.png)](docs/screenshots/upload.png) | [![Customize test dialog with marking scheme and subject grouping](docs/screenshots/settings.png)](docs/screenshots/settings.png) |

Choose **Create test** and select a file up to **25 MB**. Check the extracted choices, answer keys and formulas before starting. Use **Edit** to fix a question. [Paper formatting tips](docs/GUIDE.md#preparing-a-paper) · [Sample questions](sample.txt) · [Reading passage](reading.txt)

### 2. Take the test and review your answers

| Navigate by subject and flag questions | Check your score and read explanations |
| :---: | :---: |
| [![Exam screen with the question palette, answer options and review flags](docs/screenshots/exam.png)](docs/screenshots/exam.png) | [![Results and answer review for the sample exam](docs/screenshots/review.png)](docs/screenshots/review.png) |

Use **Save & exit** to resume later from **My tests**. Active timers keep running after exit. Choose **Submit test** to finish, then **Customize & retake** to practise again.

### 3. Decide what to study next

[![Subject performance with accuracy bars and a suggestion to review reasoning](docs/screenshots/subjects.png)](docs/screenshots/subjects.png)

Filter the dashboard by paper and date. **Accuracy** counts answered questions with a known key. **Attempt rate** includes all questions. **Net score** reflects negative marking. The trend chart shows your last 12 graded attempts.

### Android preview

| Dashboard | Practice exam | Answer review |
| :---: | :---: | :---: |
| [![Mobile dashboard](docs/screenshots/phone-dashboard.png)](docs/screenshots/phone-dashboard.png) | [![Mobile test with a selected answer](docs/screenshots/phone-exam.png)](docs/screenshots/phone-exam.png) | [![Mobile results and answer review](docs/screenshots/phone-review.png)](docs/screenshots/phone-review.png) |

Select any screenshot to enlarge it. The images use the web app and the APK interface in a phone-sized browser, with sample questions and demonstration scores.

## Accounts and privacy

- **Guest:** Start immediately. Anyone using the same browser profile or app can see guest attempts.
- **Local account:** Choose **Sign in → Create free account** for password-protected history. Keep an encrypted backup. There is no password reset.
- **Move between devices:** Export a `.paperprep` backup and restore it on another device. On Windows, you can also save an encrypted profile in a synced Drive folder.
- **Google sign-in:** Requires a configured OAuth client in a standard browser. The desktop and Android apps use local accounts and files.

PaperPrep processes papers on your device. Clearing site data or uninstalling the app can erase local history. [Storage, backups and Google Drive setup →](docs/GUIDE.md#accounts-storage-and-privacy)

## Contribute

Found a question that imports incorrectly? A short, fictional example with the expected answer makes a useful bug report. You can also help test Android devices, improve accessibility or correct the guides.

**[Report a bug](https://github.com/IceJocker/PaperPrep/issues/new?template=bug.yml)** · **[Suggest a feature](https://github.com/IceJocker/PaperPrep/issues/new?template=feature.yml)** · **[Contribution guide](CONTRIBUTING.md)** · **[Contributors](https://github.com/IceJocker/PaperPrep/graphs/contributors)**

## Project resources

[Install and update](docs/SETUP.md) · [Build from source](docs/GUIDE.md#building-the-packages-on-windows) · [Run the tests](docs/GUIDE.md#running-the-tests) · [Credits](CREDITS.md) · [Release history](https://github.com/IceJocker/PaperPrep/releases)

**© 2026 [IceJocker](https://github.com/IceJocker)** · [SealView](https://github.com/IceJocker/SealView) · [FetchX](https://github.com/IceJocker/FetchX)
