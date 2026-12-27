# PaperPrep guide

Turn a question paper into a timed practice exam. Import a PDF, Word document,
image or text file, review the detected answers, then track your progress by subject.

**[Open PaperPrep online](https://icejocker.github.io/PaperPrep/)** ·
[Windows EXE](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.exe) ·
[Android APK](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.apk) ·
[Release notes and checksums](https://github.com/IceJocker/PaperPrep/releases/latest)

The web edition downloads its document reader on first use. Papers are processed
on your device. Local history stays in that browser profile; use encrypted backups
to move it between devices. GitHub Pages projects on the same hostname share
browser storage. Avoid using sensitive papers on a shared device.

See [installation instructions](SETUP.md). Both packaged versions start
on the dashboard and run without a separate Python installation.

## Building the packages on Windows

Install 64-bit Python 3.12, then run these commands in the project folder:

```powershell
py -m pip install -r requirements.txt
py -m pip install pyinstaller playwright urllib3
py packaging_tools.py
py build_android.py
py package_checks.py windows
py package_checks.py android
py apk_checks.py
py desktop_checks.py
```

The EXE opens a Windows Forms window using Microsoft Edge WebView2. The
build requires .NET Framework 4.8 and downloads the WebView2 SDK from NuGet.
Install the Evergreen WebView2 Runtime on PCs that lack it. Close PaperPrep
before building or running the window test. Desktop data lives under
`%LOCALAPPDATA%\PaperPrep\WebView2`. The local reader stops when you close
the window. To copy earlier data, see [installation instructions](SETUP.md). Direct
Google OAuth requires the browser version; desktop users can use synced files.

The Android build downloads the JDK, Android SDK components and offline
runtime dependencies into `%TEMP%\opencode`. The package checks need Chrome.
The Android checks load assets from the APK into touch-enabled Chrome and
simulate the native backup bridge. Test on a phone
before publishing, including opening documents, exporting backups and resuming.

Keep a secure private backup of `%LOCALAPPDATA%\PaperPrep\signing` including
both the keystore and password. Keep these files out of GitHub. Android updates
need the same signing key and an increased `versionCode` in `android/AndroidManifest.xml`.
Publish binaries from `dist` as GitHub Release assets after reviewing licenses.
The Windows executable is unsigned.

## Running the Windows source version

Double-click **Start PaperPrep.bat** and keep its console open while using the app.
Open http://127.0.0.1:5055/ in Chrome or Edge. The **Dashboard** is the default
page. **Create test** opens the uploader. Closing the console stops the local server.

On a fresh PC install 64-bit Python 3.12 and run `py -m pip install -r requirements.txt`
from this folder first. Run `py -m unittest` to check import and scoring-key recognition.

## Preparing a paper

Choose **Try sample test** or upload a paper up to 25 MB. PDF, DOCX, ODT, TXT,
RTF, JPG, PNG and WebP are supported. Convert legacy DOC files to DOCX first.
For best results, use one column with consecutive numbered questions and
two to six labeled choices. See [sample.txt](../sample.txt) for inline answers. Alternatively,
put a heading `Answer Key` above pairs like `1-C 2-B 3-C 4-A 5-D`.

English OCR and rule-based recognition can miss answers, equations and complex
layouts. Supported CBT result PDFs with Q. numbers and red/green choices
preserve formula images and diagrams. Check extracted text and edit questions
before starting. Only single-choice questions with known keys contribute to the
score. Default scoring is +1 correct, 0 wrong, 0 skipped.

**Customize test** opens automatically when an upload yields questions. Choose
**Save & review** or **Keep defaults** to continue. Use **Customize test**
on the review page to change marks, deductions, subject
grouping and timing for future attempts. Enter a positive number for the amount
to deduct. Subject names come from headings like `Section: Mathematics` or
`Subject: Science`. Without headings, the app uses topic keywords. The Windows
reader also uses a local English sentence model. Uncertain matches can appear as
Unclassified. Use Adjust to rename or merge subjects and Edit to correct a
single question. The counts, test sections and timer fields follow the groups.

Choose untimed, a single test timer, or individual subject timers. In subject
mode, 0 minutes leaves that subject untimed. Switching pauses the previous
subject's countdown. The active timer continues after exit. Expired sections
lock; when none remain the attempt is submitted.

**Enlarge** opens a zoomable view. PDF superscripts and supported frequency
tables are formatted automatically. Some embedded equations and the pie chart
in the supplied RRB paper have verified transcriptions in `visuals.js`.
Unrecognized graphics use the original image, so resolution depends on the PDF.

For reading comprehension, place `Passage (Questions 1–3)` above the paragraphs,
followed by the numbered questions and options. Without a range, the passage
continues to the next passage, section, or `End of passage` line. Check the links
during review and use **Add passage** or **Edit passage & range** to correct them.
The wide-screen exam shows a separately scrollable passage beside the questions.
**How it works → Try a passage sample** opens an example.

## Accounts, storage and privacy

Each person runs PaperPrep locally. No hosted database or paid hosting is
required. A new tab starts in guest mode. Use **Sign in** to open your own
history. Account sessions end when the page reloads. Save and sign out before
closing the window, and wait for the save indicator. Don't edit a profile on
two devices or tabs simultaneously.

* **Guest:** Existing tests and settings remain in this browser's local storage.
  Guest data is visible to anyone using that browser profile. Once signed in,
  select your account → **Copy guest attempts** to copy your history. Guest
  originals remain until you delete them in guest mode.
* **Create free account:** A local username and password protect your saved
  history and settings. Use the same browser profile and site address each time.
  Clearing site data removes local accounts. Browser storage is limited; use
  a profile file for a large collection.
* **Google Drive for desktop — no developer setup:** With Google Drive for
  desktop installed, choose **Sign in → Create profile file** and save the
  `.paperprep` file in your synced My Drive folder. Choose a strong password.
  Later, use **Open file** and enter that password. Choose the same file on
  another computer after Drive finishes syncing. PaperPrep confirms the file
  write; Drive for desktop handles cloud sync. This requires a browser that
  supports the File System Access API. A regular local folder also works.
* **Continue with Google:** Available in a standard browser after the one-time setup below. Google
  handles authentication. PaperPrep uses the account email for display and the
  private Drive app data folder for attempts and settings. No Gmail access.
  The files are hidden in Drive, scoped to the project and signed-in user.
  Data is sent directly from the browser to Google. OAuth access tokens stay
  in memory; reconnect when prompted. Sign out and back in to fetch changes
  made on another device. Signing out of PaperPrep does not sign out of Google.
  Removing the app's data in Google Drive can permanently erase that history.

Original papers are processed on your device. Saved attempts may include the
extracted questions, passages, graphics, options, answer keys, responses, flags
and timer state. Google API sync stores these as JSON in the user's Drive.
Local accounts, profile files and downloadable backups use AES-GCM with a
password-derived key (PBKDF2-SHA256, 600,000 iterations, random salt and IV).
There is no password reset. **Account → Download encrypted backup** exports
an independent snapshot. **Sign in → Restore an encrypted backup** opens it
as a new local account. PaperPrep does not remove the original copy.

## One-time Google sign-in setup for a GitHub release

The app owner needs a Google Cloud project to identify the app. Google handles
the sign-in and users supply their own Drive storage. No service account or
shared database is involved. Google quotas and consent policies apply.

1. In [Google Cloud](https://console.cloud.google.com/), create or select a
   project. Enable the **Google Drive API**.
2. In Google Auth Platform, configure Branding, support contact, and External
   audience. In Data Access, include `openid`, `email`, `profile`, and
   `https://www.googleapis.com/auth/drive.appdata`. Add your account under
   Test users while testing.
3. In [Clients](https://console.cloud.google.com/auth/clients), create a
   **Web application** OAuth client. Add `http://127.0.0.1:5055` and
   `http://localhost:5055` as authorized JavaScript origins for local testing.
   For a hosted edition, add its HTTPS origin without a path or trailing slash.
   This uses the Google Identity Services popup token flow.
4. Paste the **public client ID** into `google-config.js` before distribution.
   For a local override, choose **Sign in → Set up Google Drive**. Never
   distribute a client secret, credentials JSON, service key or access token.
5. Test in a normal browser with pop-ups enabled. Check history after signing
   out and signing in again. Before inviting general users, publish the OAuth
   app and complete any Google-required branding or verification steps.
   Test mode only allows approved test users. Everyone should use the same
   project; changing projects changes the app data folder.

Run `py build_pages.py` on the Windows build machine to generate `build/pages`.
Publish its contents at the root of the `gh-pages` branch, including `.nojekyll`.
This version uses Pyodide, PDF.js and Tesseract.js in the browser. The Windows
edition uses the Python OCR server. Keep the server bound to loopback.
Review the dependency licenses below before distributing a release.

## Progress dashboard

Only completed attempts count. Accuracy is correct divided by attempted
questions with a key. Attempt rate includes all questions. Net percentage
reflects negative marking and skipped questions with known keys. Elapsed times
include breaks. Use the paper name and period filters to compare similar
attempts. The chart shows up to 12 recent graded attempts. Select a history row
to review the corresponding answers.

## Running the tests

Run `py -m unittest -v` for the document parser and API checks.
For end-to-end tests, install the optional test dependency with
`py -m pip install playwright`, then run `py browser_checks.py` with Chrome
installed. To use Edge, set `$env:PAPERPREP_BROWSER='msedge'` in PowerShell first.
The browser checks use a temporary server and disposable profiles. They exercise
local accounts and encrypted backup files, use a sandbox file in place of the
native file picker, and simulate Google Identity and Drive responses.
For a live Google check, use an authorized Google test account with your own
configured web client ID, save a sample attempt and verify it after signing
out and signing back in on another browser.

Local assets: Inter (SIL OFL), Lucide (ISC/MIT), English trained data from
Tesseract tessdata_fast (Apache 2.0). PyMuPDF is distributed under AGPL/commercial terms.
`subjects.onnx` and `tokenizer.json` are from Xenova/all-MiniLM-L6-v2
(Apache 2.0, see MiniLM-model-card.md and OCR-LICENSE.txt for the license text).
