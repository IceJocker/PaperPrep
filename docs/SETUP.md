# Install and use PaperPrep

[Home](../README.md) · [Latest release](https://github.com/IceJocker/PaperPrep/releases/latest) · [Detailed guide](GUIDE.md)

## Web

1. Open [PaperPrep online](https://icejocker.github.io/PaperPrep/) in Chrome or Edge.
2. Choose **Try sample test** or **Create test**. Keep the page open while the document reader downloads on first use.
3. Use the same browser profile and address to return to your history. Private browsing can discard it when you close the window.

The web app processes files in your browser. GitHub Pages projects on the same hostname share browser storage. Use the installed edition for sensitive papers.

## Windows

1. [Download PaperPrep.exe](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.exe) to a folder you can keep, such as `Documents\PaperPrep`. You need Windows 10 or 11 x64. Python is bundled.
2. The executable is unsigned. Verify the source and [checksum](#verify-a-download) if Windows warns you about the publisher.
3. Double-click the EXE and allow a few seconds for startup. The dashboard opens in a separate window. Pin it to the taskbar for later use.
4. In an exam, choose **Fullscreen** or press **F11**. Press **Esc** to return.

**Moving from the earlier local browser version?** In the Windows app choose **Sign in → Import browser history & accounts**. Keep that window open. In the browser profile you used previously, visit `http://127.0.0.1:5055/#copy` and enter the displayed code within three minutes. This copies local attempts and accounts once and skips existing entries. For the GitHub Pages edition use an encrypted backup instead.

## Android

1. [Download PaperPrep.apk](https://github.com/IceJocker/PaperPrep/releases/latest/download/PaperPrep.apk) on Android 8 or newer. Update Android System WebView first.
2. In **Files → Downloads**, open the APK. If Android asks, allow the app opening the APK to install unknown apps. Confirm **Install**, then turn that permission off again.
3. Open PaperPrep and try a sample test. Use **Create test** to choose a local file or photo. Offline OCR can take time on long scans.

The APK is signed and distributed directly through GitHub. Its interface has been tested in mobile emulation. If you test on a phone, [tell us which Android and WebView versions you used](https://github.com/IceJocker/PaperPrep/issues/new?template=bug.yml) when reporting a problem.

## Your first exam

1. Select a file. PDF, DOCX, ODT, RTF, TXT, JPG, PNG and WebP are supported up to 25 MB. Convert `.doc` files to `.docx`.
2. Choose **Keep defaults** for +1 per correct answer with no deductions. For negative marking, enter the amount to deduct as a positive number. Select one timer, subject timers or untimed practice.
3. Choose **Save & review** if you changed settings. Check extracted questions and keys. English OCR can miss formulas or merge columns. [See formatting examples](GUIDE.md#preparing-a-paper).
4. Select **Start test**. Use the palette to revisit questions. **Save & exit** preserves answers while the active timer keeps running.
5. Choose **Submit test** and confirm. Open **View dashboard** to compare scores.

## Backups and updates

Sign in to a local account and copy any guest attempts you want to keep. Choose **Download encrypted backup** from the account menu. Store the `.paperprep` file and its password safely. To check the backup, choose **Sign in → Restore an encrypted backup** and use a new username.

- **Windows:** Close PaperPrep, replace the EXE and reopen it. Keep `%LOCALAPPDATA%\PaperPrep` intact.
- **Android:** Install a newer signed APK over the existing version. Uninstalling first deletes local app data.
- **Web:** Reload after saving. Clearing site storage can delete your accounts.

## Verify a download

Compare the SHA-256 value with the entry for the same file and release in [SHA256SUMS.txt](https://github.com/IceJocker/PaperPrep/releases/latest/download/SHA256SUMS.txt). In PowerShell, from the download folder:

```powershell
Get-FileHash .\PaperPrep.exe -Algorithm SHA256
Get-FileHash .\PaperPrep.apk -Algorithm SHA256
```

Run the command for your file. If the value differs, do not launch the download.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Desktop window fails to start | Close any older PaperPrep server using port 5055. Install or repair the [Microsoft WebView2 Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) and check .NET Framework 4.8. |
| History looks empty | Check guest versus signed-in mode. The website, desktop app and phone keep separate copies. |
| A question is ungraded | Use **Edit** during review to add its correct option. Only known answer keys count toward the score. |
| Storage is full | Export and verify an encrypted backup before removing old attempts. On Windows use a profile file for large collections. |
| A scan imports poorly | Try a sharp, upright, single-column image. Split large papers into smaller files. |
