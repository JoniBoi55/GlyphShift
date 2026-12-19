# GlyphShift

**GlyphShift** is a cross-platform encoding, encryption, and steganography toolkit available as both a **Windows/Desktop app (Tkinter)** and a **Mobile/Android app (Flet)**. It encodes text or binary files into custom Unicode alphabets, hides payloads invisibly inside decoy messages, and embeds encrypted data inside PNG images.

---

## Project Structure

```text
GlyphShift/
├── GlyphShift_desktop/
│   ├── icon.ico
│   └── main.py          # Tkinter Desktop application
├── GlyphShift_mobile/
│   ├── assets/
│   │   └── icon.png     # App launcher icon for Flet mobile builds (512x512+ PNG)
│   ├── icon.ico
│   ├── main.py          # Flet Mobile / Android application
│   └── pyproject.toml   # Flet project & build configuration
└── README.md
```

---

## Core Features (Desktop & Mobile)

- **50+ Built-in Unicode Presets:** Encode data into dozens of custom bases across 6 categories:
  - **Invisible & Zero-Width:** Variation Selectors (`Base-256` & `Base-16`), Unicode Tags (`Base-95`), Zero-Width joiners, and Stealth Whitespace.
  - **Ultra-Dense & Braille:** CJK Giga-Dense (`Base-16384`), Hangul (`Base-8192`), Yi Syllables (`Base-1024`), and Binary/Unicode Braille (`Base-256`).
  - **Ancient & Historic Scripts:** Egyptian Hieroglyphs, Cuneiform, Linear B, Elder Futhark Runes, Ogham, Gothic, and Phoenician.
  - **Phonetic & World Scripts:** IPA Extensions, Shavian, Devanagari, and N'Ko.
  - **Standard & Numerals:** Base85, Base64, Unicode Roman Numerals, Hex, Binary, plus Multi-Letter Roman Numerals (`Base-4000` on Desktop).
  - **Symbols, Games & Misc:** Emojis, Playing Cards, Mahjong Tiles, Chess pieces, I Ching Hexagrams, Moon Phases, and DNA nucleotides (`ACGT`).
- **Invisible Decoy Text Wrapping (`🎭`):** Automatically converts payloads into invisible Unicode characters and hides them seamlessly inside ordinary cover messages.
- **PNG Image Steganography (`🖼️ Hide PNG` / `🔍 Read PNG`):** Embeds text or files inside the least-significant bits (LSB) of RGB pixels in lossless PNG images—and extracts them back with automatic file-type detection.
- **Optional Zlib Compression & Password Encryption:**
  - **Compression:** Shrinks payloads with `zlib` before encoding whenever it reduces byte size.
  - **Encryption:** Protects data using PBKDF2-HMAC-SHA256 (`100,000` iterations) with a SHA-256 counter-mode stream cipher and MAC integrity check.
- **Cross-Platform Compatibility:** Payloads, decoy messages, and steganography PNGs created on Desktop can be decrypted and decoded on Mobile (and vice versa).

---

## Desktop vs. Mobile Versions

| Feature | Desktop App (`GlyphShift_desktop`) | Mobile App (`GlyphShift_mobile`) |
| :--- | :--- | :--- |
| **UI Framework** | Native Tkinter Dark UI | Material Dark UI via Flet (Android / iOS / Desktop) |
| **Preset Selection** | Searchable 2-column popup with live hover glyph previews | Category filter + Preset dropdown |
| **Custom Alphabets** | Edit any custom character set directly in the toolbar | Built-in preset library |
| **File Handling** | Native Windows Drag & Drop + File Dialogs | Async Android/Mobile File Picker & Save Service |
| **Stego PNG Export** | Saves directly to disk | Streams in-memory PNG bytes to mobile storage |

---

## Installation & Usage

### 1. Clone the Repository
```bash
git clone https://github.com
cd GlyphShift
```

### 2. Run the Desktop Version
Requires **Python 3.10+**, **Tkinter**, and **Pillow**:
```bash
cd GlyphShift_desktop
pip install pillow
python main.py
```

### 3. Run the Mobile Version
Requires **Python 3.10+**, **Flet**, and **Pillow**:
```bash
cd GlyphShift_mobile
pip install flet pillow
flet run
```

---

## Building Executables & Packages

### Build Windows `.exe` (Desktop)
Use **PyInstaller** inside `GlyphShift_desktop` to bundle the app and `icon.ico` into a standalone single-file executable:
```bash
cd GlyphShift_desktop
pip install pyinstaller pillow
pyinstaller --noconfirm --onefile --windowed --icon=icon.ico --add-data "icon.ico;." --name GlyphShift main.py
```
The compiled executable will appear in `GlyphShift_desktop/dist/GlyphShift.exe`.

### Build Android `.apk` (Mobile)
Flet automatically generates Android launcher and adaptive icons from `GlyphShift_mobile/assets/icon.png` (must be a square `.png`, not `.ico`):

```bash
cd GlyphShift_mobile
flet build apk --project GlyphShift --product "GlyphShift" --android-adaptive-icon-background "#18181b" --splash-color "#18181b" --splash-dark-color "#18181b"
```
*(Optional: If packaging Flet as a Windows desktop `.exe` instead, use `flet pack main.py --icon icon.ico`.)*

The signed/release APK will be generated in `GlyphShift_mobile/build/apk/`.
