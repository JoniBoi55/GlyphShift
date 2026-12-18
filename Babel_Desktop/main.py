import random
import sys
import zlib
import ctypes
from ctypes import wintypes
import hashlib
import random
import secrets
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import zlib
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import os
from PIL import Image

def resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)

# --- Configuration & Alphabets ---
def _seq(start: int, count: int, skip: set[int] = frozenset()) -> str:
    return "".join(chr(cp) for cp in range(start, start + count) if cp not in skip)

_WEIGHTS = [0x40, 0x80, 0x04, 0x20, 0x02, 0x10, 0x01, 0x08]
_BRAILLE_BIN = "".join(
    chr(0x2800 + sum(_WEIGHTS[b] for b in range(8) if (i >> b) & 1))
    for i in range(256)
)
_BRAILLE_UNI = _seq(0x2800, 256)

# Invisible Unicode Alphabets
_INVIS_VS_16 = _seq(0xFE00, 16)
_INVIS_VS_256 = _INVIS_VS_16 + _seq(0xE0100, 240)
_INVIS_TAGS_95 = _seq(0xE0020, 95)
_INVIS_ZW_8 = "\u200b\u200c\u200d\u2060\u2061\u2062\u2063\u2064"
_INVIS_ZW_4 = "\u200b\u200c\u200d\ufeff"
_STEALTH_SPACE_8 = "\u2002\u2003\u2004\u2005\u2006\u2008\u2009\u200a"

_ROMAN_PAIRS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
    (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]

def _build_roman() -> tuple[list[str], dict[str, int]]:
    table = ["N"]
    for num in range(1, 4000):
        rem, parts = num, []
        for val, sym in _ROMAN_PAIRS:
            c, rem = divmod(rem, val)
            if c:
                parts.append(sym * c)
        table.append("".join(parts))
    return table, {r: i for i, r in enumerate(table)}

ROMAN_TABLE, ROMAN_LOOKUP = _build_roman()

# Format: "Preset Name": (alphabet_string, windows_font_family, category)
_PRESET_DEFS: dict[str, tuple[str, str, str]] = {
    # Invisible
    "Invisible Variation Selectors (256)": (_INVIS_VS_256, "Courier New", "Invisible"),
    "Invisible Unicode Tags (95)": (_INVIS_TAGS_95, "Courier New", "Invisible"),
    "Invisible Variation Selectors (16)": (_INVIS_VS_16, "Courier New", "Invisible"),
    "Invisible Zero-Width + Math (8)": (_INVIS_ZW_8, "Courier New", "Invisible"),
    "Stealth Whitespace (8)": (_STEALTH_SPACE_8, "Courier New", "Invisible"),
    "Invisible Zero-Width (4)": (_INVIS_ZW_4, "Courier New", "Invisible"),
    # Ultra-Dense & Braille
    "CJK Giga-Dense (16384)": (_seq(0x4E00, 16384), "Microsoft YaHei", "Ultra-Dense & Braille"),
    "Korean Hangul Dense (8192)": (_seq(0xAC00, 8192), "Microsoft YaHei", "Ultra-Dense & Braille"),
    "CJK Ultra-Dense (4096)": (_seq(0x4E00, 4096), "Microsoft YaHei", "Ultra-Dense & Braille"),
    "Yi Syllables (1024)": (_seq(0xA000, 1024), "Microsoft YaHei", "Ultra-Dense & Braille"),
    "Canadian Syllabics (512)": (_seq(0x1400, 512), "Segoe UI Historic", "Ultra-Dense & Braille"),
    "Accidental Base-257 (+space)": (_BRAILLE_UNI + " ", "Segoe UI Symbol", "Ultra-Dense & Braille"),
    "Binary Braille (256)": (_BRAILLE_BIN, "Segoe UI Symbol", "Ultra-Dense & Braille"),
    "Unicode Braille (256)": (_BRAILLE_UNI, "Segoe UI Symbol", "Ultra-Dense & Braille"),
    "CJK Unified (256)": (_seq(0x4E00, 256), "Microsoft YaHei", "Ultra-Dense & Braille"),
    "Braille No-Blank (255)": (_BRAILLE_BIN[1:], "Segoe UI Symbol", "Ultra-Dense & Braille"),
    # Ancient & Historic Scripts
    "Egyptian Hieroglyphs (256)": (_seq(0x13000, 256), "Segoe UI Historic", "Ancient & Historic"),
    "Cuneiform Tablets (256)": (_seq(0x12000, 256), "Segoe UI Historic", "Ancient & Historic"),
    "Linear B Syllabary (88)": (_seq(0x10000, 88), "Segoe UI Historic", "Ancient & Historic"),
    "Cypriot Syllabary (55)": (_seq(0x10800, 57, {0x10806, 0x10807, 0x10809, 0x10836}), "Segoe UI Historic", "Ancient & Historic"),
    "Glagolitic Slavic (47)": (_seq(0x2C00, 47), "Segoe UI Historic", "Ancient & Historic"),
    "Old Persian Cuneiform (42)": (_seq(0x103A0, 48, {0x103C4, 0x103C5, 0x103C6, 0x103C7}), "Segoe UI Historic", "Ancient & Historic"),
    "Ogham Irish Tree Script (29)": (_seq(0x1680, 29), "Segoe UI Historic", "Ancient & Historic"),
    "Gothic Alphabet (27)": (_seq(0x10330, 27), "Segoe UI Historic", "Ancient & Historic"),
    "Elder Futhark Runes (24)": (_seq(0x16A0, 24), "Segoe UI Historic", "Ancient & Historic"),
    "Phoenician Abjad (22)": (_seq(0x10900, 22), "Segoe UI Historic", "Ancient & Historic"),
    "Imperial Aramaic Abjad (22)": (_seq(0x10840, 22), "Segoe UI Historic", "Ancient & Historic"),
    # Phonetic & World Scripts
    "IPA Phonetic Extensions (96)": (_seq(0x0250, 96), "Segoe UI", "Phonetic & World"),
    "IPA Vowels & Consonants (64)": (_seq(0x0250, 64), "Segoe UI", "Phonetic & World"),
    "Shavian Phonetic (48)": (_seq(0x10450, 48), "Segoe UI Historic", "Phonetic & World"),
    "Devanagari Sanskrit (46)": (_seq(0x0905, 53, {0x090D, 0x090E, 0x0911, 0x0912, 0x0929, 0x0931, 0x0934}), "Nirmala UI", "Phonetic & World"),
    "N'Ko West African (31)": (_seq(0x07CA, 31), "Nirmala UI", "Phonetic & World"),
    # Numerals & Standard
    "Roman Numerals (Multi-Letter 4000)": ("ROMAN_4000", "Courier New", "Numerals & Standard"),
    "Base85 / Ascii85": ("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~", "Courier New", "Numerals & Standard"),
    "Base64 Standard": ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", "Courier New", "Numerals & Standard"),
    "Base-29 Default": ("abcdefghijklmnopqrstuvwxyz ,.", "Courier New", "Numerals & Standard"),
    "Unicode Roman Numerals (16)": ("ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩⅪⅫⅬⅭⅮⅯ", "Segoe UI Symbol", "Numerals & Standard"),
    "Hex (16)": ("0123456789ABCDEF", "Courier New", "Numerals & Standard"),
    "Binary (2)": ("01", "Courier New", "Numerals & Standard"),
    # Symbols, Games & Misc
    "Math Operators (256)": (_seq(0x2200, 256), "Segoe UI Symbol", "Symbols & Misc"),
    "Geometric Shapes & Arrows (256)": (_seq(0x25A0, 96) + _seq(0x2190, 112) + _seq(0x2B00, 48), "Segoe UI Symbol", "Symbols & Misc"),
    "I Ching Hexagrams (64)": (_seq(0x4DC0, 64), "Segoe UI Symbol", "Symbols & Misc"),
    "Domino Tiles (64)": (_seq(0x1F030, 64), "Segoe UI Symbol", "Symbols & Misc"),
    "Alchemical Symbols (64)": (_seq(0x1F700, 64), "Segoe UI Symbol", "Symbols & Misc"),
    "Box-Drawing Maze (64)": (_seq(0x2500, 64), "Segoe UI Symbol", "Symbols & Misc"),
    "True Wingdings / Dingbats (64)": (_seq(0x2701, 64), "Segoe UI Symbol", "Symbols & Misc"),
    "Emoji Base64 (64)": ("😀😁😂🤣😃😄😅😆😉😊😋😎😍😘🥰😗😙😚🙂🤗🤩🤔🤨😐😑😶🙄😏😣😥😮🤐😯😪😫🥱😴😌😛😜😝🤤😒😓😔😕🙃🤑😲☹🙁😖😞😟😤😢😭😦😧😨😩🤯😬😰😱🥵🥶", "Segoe UI Emoji", "Symbols & Misc"),
    "Playing Cards Deck (52)": ("".join(chr(0x1F0A0 + s * 16 + r) for s in range(4) for r in (*range(1, 12), 13, 14)), "Segoe UI Symbol", "Symbols & Misc"),
    "Mahjong Tiles (44)": (_seq(0x1F000, 44), "Segoe UI Symbol", "Symbols & Misc"),
    "Cursed Base32 (32)": ("ඞ👽👾🗿💀🤡🔥💩👀🧠🦴🦷👁👄👅🫀🫁🦠🛸🦖🦈🐙🦀🐝🍄🌶🥑🥨🧀🍕🌮🍩", "Segoe UI Emoji", "Symbols & Misc"),
    "Chess & Checkers (16)": ("♔♕♖♗♘♙♚♛♜♝♞♟⛀⛁⛂⛃", "Segoe UI Symbol", "Symbols & Misc"),
    "Weather & Sky (16)": ("☀☁☂☃☄★☆☉☊☋☌☍☔☕⛄⛅", "Segoe UI Symbol", "Symbols & Misc"),
    "Zodiac & Planets (12)": ("♈♉♊♋♌♍♎♏♐♑♒♓", "Segoe UI Symbol", "Symbols & Misc"),
    "Moon Phases (8)": ("🌑🌒🌓🌔🌕🌖🌗🌘", "Segoe UI Emoji", "Symbols & Misc"),
    "Musical Notes Basic (7)": ("♩♪♫♬♭♮♯", "Segoe UI Symbol", "Symbols & Misc"),
    "Poker Dice Cards (6)": ("🂡🂮🂭🂫🂪🂩", "Segoe UI Symbol", "Symbols & Misc"),
    "Dice (6)": ("⚀⚁⚂⚃⚄⚅", "Segoe UI Emoji", "Symbols & Misc"),
    "DNA Nucleotides (4)": ("ACGT", "Courier New", "Symbols & Misc"),
}

CATEGORY_ORDER = [
    "Invisible",
    "Ultra-Dense & Braille",
    "Numerals & Standard",
    "Ancient & Historic",
    "Phonetic & World",
    "Symbols & Misc",
]

def get_base_size(alpha: str) -> int:
    return 4000 if alpha == "ROMAN_4000" else len(alpha)

PRESETS = dict(sorted(_PRESET_DEFS.items(), key=lambda x: get_base_size(x[1][0]), reverse=True))
for _k, (_a, _, _) in PRESETS.items():
    assert _a == "ROMAN_4000" or len(_a) == len(set(_a)), f"Duplicate chars in {_k}"

def get_base_size(alpha: str) -> int:
    return 4000 if alpha == "ROMAN_4000" else len(alpha)

INPUT_FONT = (
    ("Consolas", 11)
    if sys.platform == "win32"
    else ("Menlo", 12)
    if sys.platform == "darwin"
    else ("Liberation Mono", 11)
)

def get_font(preset: str, alpha: str, size: int = 11) -> tuple[str, int]:
    if sys.platform != "win32":
        return ("Menlo", size + 1) if sys.platform == "darwin" else ("DejaVu Sans Mono", size)
    if preset in PRESETS:
        return (PRESETS[preset][1], size)
    return ("Segoe UI Historic" if any(ord(c) > 0x024F for c in alpha) else "Consolas", size)


def is_invisible(alpha: str) -> bool:
    if not alpha or alpha == "ROMAN_4000":
        return False
    return all(
        not c.isprintable()
        or (0xFE00 <= ord(c) <= 0xFE0F)
        or (0xE0000 <= ord(c) <= 0xE01EF)
        or (0x2000 <= ord(c) <= 0x200F)
        or (0x2060 <= ord(c) <= 0x2064)
        or c == "\ufeff"
        for c in alpha
    )

def to_base(data: bytes, alpha: str) -> str:
    if not data:
        return ""
    is_roman = alpha == "ROMAN_4000"
    if not is_roman and (len(alpha) < 2 or len(set(alpha)) != len(alpha)):
        raise ValueError("Alphabet must have 2+ unique characters.")

    base = 4000 if is_roman else len(alpha)
    if base == 256 and not is_roman:
        return "".join(alpha[b] for b in data)

    zeros = len(data) - len(data.lstrip(b"\x00"))
    num = int.from_bytes(data, "big")
    digits = []
    while num > 0:
        num, rem = divmod(num, base)
        digits.append(ROMAN_TABLE[rem] if is_roman else alpha[rem])

    if is_roman:
        return "·".join(["N"] * zeros + list(reversed(digits)))
    return (alpha[0] * zeros) + "".join(reversed(digits))

def from_base(text: str, alpha: str) -> bytes:
    if not text:
        return b""
    is_roman = alpha == "ROMAN_4000"
    if not is_roman and (len(alpha) < 2 or len(set(alpha)) != len(alpha)):
        raise ValueError("Alphabet must have 2+ unique characters.")

    if is_roman:
        tokens = [t.strip().upper() for t in text.split("·") if t.strip()]
        zeros = 0
        for t in tokens:
            if t == "N":
                zeros += 1
            else:
                break
        num = 0
        for t in tokens:
            if t not in ROMAN_LOOKUP:
                raise ValueError(f"Invalid Roman numeral: {t!r}")
            num = num * 4000 + ROMAN_LOOKUP[t]
    else:
        base = len(alpha)
        lookup = {ch: i for i, ch in enumerate(alpha)}
        if base == 256:
            try:
                return bytes(lookup[ch] for ch in text)
            except KeyError as e:
                raise ValueError(f"Character not in alphabet: {e.args[0]!r}")
        zeros = 0
        for ch in text:
            if ch == alpha[0]:
                zeros += 1
            else:
                break
        num = 0
        for ch in text:
            if ch not in lookup:
                raise ValueError(f"Character not in alphabet: {ch!r}")
            num = num * base + lookup[ch]

    body = b"" if num == 0 else num.to_bytes((num.bit_length() + 7) // 8, "big")
    return (b"\x00" * zeros) + body

_ZLIB_MAGIC = b"\x89Z"  # 2-byte signature to auto-detect compressed payloads on decode

def pack_bytes(data: bytes, compress: bool) -> bytes:
    if not data or not compress:
        return data
    comp = zlib.compress(data, level=9)
    # Only use compressed bytes if it actually shrinks the payload
    return (_ZLIB_MAGIC + comp) if len(comp) + len(_ZLIB_MAGIC) < len(data) else data

def unpack_bytes(data: bytes) -> tuple[bytes, bool]:
    if data.startswith(_ZLIB_MAGIC):
        try:
            return zlib.decompress(data[len(_ZLIB_MAGIC) :]), True
        except zlib.error:
            pass
    return data, False

_ENC_MAGIC = b"\x89E"  # 2-byte signature for password-encrypted payloads

def encrypt_bytes(data: bytes, password: str) -> bytes:
    if not data or not password:
        return data
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=32)
    # Generate keystream via SHA-256 counter mode
    stream = bytearray()
    for blk in range((len(data) + 31) // 32):
        stream.extend(hashlib.sha256(key + blk.to_bytes(4, "big")).digest())
    cipher = bytes(a ^ b for a, b in zip(data, stream))
    mac = hashlib.sha256(key + cipher).digest()[:8]
    return _ENC_MAGIC + salt + mac + cipher

def decrypt_bytes(data: bytes, password: str) -> tuple[bytes, bool]:
    if not data.startswith(_ENC_MAGIC):
        return data, False
    if not password:
        raise ValueError("This payload is encrypted—enter the password first.")
    if len(data) < 26:
        raise ValueError("Corrupted encrypted payload.")
    salt, mac, cipher = data[2:18], data[18:26], data[26:]
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=32)
    if not secrets.compare_digest(mac, hashlib.sha256(key + cipher).digest()[:8]):
        raise ValueError("Wrong password or corrupted payload.")
    stream = bytearray()
    for blk in range((len(cipher) + 31) // 32):
        stream.extend(hashlib.sha256(key + blk.to_bytes(4, "big")).digest())
    return bytes(a ^ b for a, b in zip(cipher, stream)), True

def bind_windows_drop(widget: tk.Widget, callback):
    if sys.platform != "win32":
        return
    GWL_WNDPROC = -4
    WM_DROPFILES = 0x0233
    shell32 = ctypes.windll.shell32
    user32 = ctypes.windll.user32

    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
    shell32.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
    shell32.DragQueryFileW.restype = wintypes.UINT
    shell32.DragFinish.argtypes = [wintypes.HANDLE]

    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.CallWindowProcW.argtypes = [ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallWindowProcW.restype = ctypes.c_ssize_t

    hwnd = widget.winfo_id()
    shell32.DragAcceptFiles(hwnd, True)
    old_proc = user32.GetWindowLongPtrW(hwnd, GWL_WNDPROC)

    def py_wndproc(h, msg, wp, lp):
        if msg == WM_DROPFILES:
            count = shell32.DragQueryFileW(wp, 0xFFFFFFFF, None, 0)
            paths = []
            for i in range(count):
                length = shell32.DragQueryFileW(wp, i, None, 0) + 1
                buf = ctypes.create_unicode_buffer(length)
                shell32.DragQueryFileW(wp, i, buf, length)
                paths.append(buf.value)
            shell32.DragFinish(wp)
            if paths:
                widget.after(10, lambda: callback(paths[0]))
            return 0
        return user32.CallWindowProcW(old_proc, h, msg, wp, lp)

    cb = WNDPROC(py_wndproc)
    widget._wndproc_ref = cb
    user32.SetWindowLongPtrW(hwnd, GWL_WNDPROC, ctypes.cast(cb, ctypes.c_void_p).value)


def parse_hex(raw: str) -> bytes:
    clean = "".join(raw.split()).removeprefix("0x").removeprefix("0X")
    if len(clean) % 2:
        clean = "0" + clean
    return bytes.fromhex(clean)

BG = "#18181b"
PANEL = "#27272a"
BORDER = "#3f3f46"
FG = "#f4f4f5"
MUTED = "#a1a1aa"
ACCENT = "#3b82f6"
ACCENT_HOVER = "#2563eb"

def guess_extension(data: bytes) -> str:
    sigs = [
        (b"\xff\xd8\xff", ".jpg"),
        (b"\x89PNG\r\n\x1a\n", ".png"),
        (b"GIF8", ".gif"),
        (b"RIFF", ".webp"),
        (b"%PDF", ".pdf"),
        (b"7z\xbc\xaf\x27\x1c", ".7z"),
        (b"PK\x03\x04", ".zip"),
        (b"Rar!\x1a\x07", ".rar"),
        (b"\x1f\x8b", ".gz"),
        (b"ID3", ".mp3"),
        (b"\xff\xfb", ".mp3"),
        (b"OggS", ".ogg"),
        (b"fLaC", ".flac"),
        (b"\x1a\x45\xdf\xa3", ".mkv"),
        (b"MZ", ".exe"),
    ]
    for magic, ext in sigs:
        if data.startswith(magic):
            return ext
    if len(data) > 12 and data[4:8] == b"ftyp":
        return ".mp4"
    try:
        text = data.decode("utf-8")
        stripped = text.lstrip()
        if any(k in stripped[:200] for k in ("import ", "def ", "class ", "#!/usr/bin/env python")):
            return ".py"
        if stripped.startswith(("{", "[")) and stripped.endswith(("}", "]")):
            return ".json"
        if stripped.startswith(("<!DOCTYPE", "<html", "<svg", "<?xml")):
            return ".html"
        return ".txt"
    except UnicodeDecodeError:
        return ".bin"

_IMG_MAGIC = b"\x89P"

def hide_in_png(cover_path: str, out_path: str, payload: bytes) -> tuple[int, int]:
    """Embeds payload bytes into the least-significant bits of RGB pixels."""
    img = Image.open(cover_path).convert("RGB")
    w, h = img.size
    header = _IMG_MAGIC + len(payload).to_bytes(4, "big")
    blob = header + payload
    total_bits = len(blob) * 8
    capacity_bits = w * h * 3

    if total_bits > capacity_bits:
        max_bytes = (capacity_bits // 8) - len(header)
        raise ValueError(f"Image too small! Holds max {max_bytes:,}B, payload is {len(payload):,}B.")

    pixels = list(img.getdata())
    bit_idx = 0
    new_pixels = []
    for r, g, b in pixels:
        if bit_idx < total_bits:
            rgb = [r, g, b]
            for ch in range(3):
                if bit_idx < total_bits:
                    byte_val = blob[bit_idx >> 3]
                    bit = (byte_val >> (7 - (bit_idx & 7))) & 1
                    rgb[ch] = (rgb[ch] & 0xFE) | bit
                    bit_idx += 1
            new_pixels.append(tuple(rgb))
        else:
            new_pixels.append((r, g, b))

    out_img = Image.new("RGB", (w, h))
    out_img.putdata(new_pixels)
    out_img.save(out_path, format="PNG")
    return len(payload), (capacity_bits // 8) - len(header)

def extract_from_png(img_path: str) -> bytes:
    """Extracts hidden payload bytes from the LSBs of a PNG image."""
    img = Image.open(img_path).convert("RGB")
    pixels = list(img.getdata())
    if len(pixels) * 3 < 48:
        raise ValueError("Image does not contain a valid hidden payload.")

    def read_bytes(start_bit: int, count: int) -> bytes:
        out = bytearray(count)
        for i in range(count * 8):
            bit_pos = start_bit + i
            px_idx, ch = divmod(bit_pos, 3)
            bit = pixels[px_idx][ch] & 1
            out[i >> 3] |= bit << (7 - (i & 7))
        return bytes(out)

    header = read_bytes(0, 6)
    if not header.startswith(_IMG_MAGIC):
        raise ValueError("No hidden Babel payload found in this image.")
    length = int.from_bytes(header[2:6], "big")
    if 48 + length * 8 > len(pixels) * 3:
        raise ValueError("Corrupted or truncated image payload.")
    return read_bytes(48, length)

class HoverTooltip:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.win: tk.Toplevel | None = None

    def show(self, x: int, y: int, title: str, alpha: str, sample: bytes):
        self.hide()
        self.win = tk.Toplevel(self.root)
        self.win.wm_overrideredirect(True)
        self.win.wm_attributes("-topmost", True)
        self.win.wm_geometry(f"+{x + 14}+{y + 10}")

        f = tk.Frame(self.win, bg="#09090b", bd=1, relief="solid", padx=12, pady=8)
        f.pack()
        font = get_font(title, alpha, 12)

        if alpha == "ROMAN_4000":
            glyphs = "N·I·II·III·IV·V…MMMCMXCIX"
            sample_txt = to_base(sample[:24], alpha)
        elif is_invisible(alpha):
            cps = " ".join(f"U+{ord(c):04X}" for c in alpha[:4])
            glyphs = f"[{cps} … {len(alpha)} hidden glyphs]"
            sample_txt = f"[{len(to_base(sample[:24], alpha))} invisible chars]"
        else:
            glyphs = alpha[:24] + ("…" if len(alpha) > 24 else "")
            sample_txt = to_base(sample[:24], alpha)

        tk.Label(f, text=f"{title}  •  Base-{get_base_size(alpha)}", fg="#60a5fa", bg="#09090b", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        tk.Label(f, text=f"Glyphs:  {glyphs}", fg=FG, bg="#09090b", font=font, anchor="w").pack(fill="x", pady=(4, 2))
        tk.Label(f, text=f"Sample:  {sample_txt}", fg="#fbbf24", bg="#09090b", font=font, anchor="w").pack(fill="x")

    def hide(self):
        if self.win:
            self.win.destroy()
            self.win = None
class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Custom Base Converter")
        self.root.configure(bg=BG)
        self.root.geometry("820x560")
        self.tip = HoverTooltip(root)
        self.popup: tk.Toplevel | None = None
        ico = resource_path("icon.ico")
        if os.path.exists(ico):
            self.root.iconbitmap(ico)


        top = tk.Frame(root, bg=BG)
        top.pack(fill="x", padx=12, pady=(10, 6))

        tk.Label(top, text="Preset:", bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.preset_var = tk.StringVar(value="Binary Braille (256)")
        self.preset_btn = tk.Button(
            top, textvariable=self.preset_var, bg=PANEL, fg=FG, activebackground=BORDER,
            activeforeground=FG, relief="flat", padx=10, pady=3, cursor="hand2", command=self.toggle_picker
        )
        self.preset_btn.pack(side="left", padx=6)
        self.preset_btn.bind(
            "<Enter>",
            lambda e: self.tip.show(e.x_root, e.y_root, self.preset_var.get(), self.alpha_var.get(), self.preview_bytes()),
        )
        self.preset_btn.bind("<Leave>", lambda _: self.tip.hide())

        tk.Label(top, text="Alphabet:", bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(8, 0))
        self.alpha_var = tk.StringVar(value=_BRAILLE_BIN)
        self.alpha_var.trace_add("write", lambda *_: self.on_alpha_change())
        self.alpha_entry = tk.Entry(
            top, textvariable=self.alpha_var, width=20, bg=PANEL, fg=FG, insertbackground=FG,
            relief="flat", font=get_font("Binary Braille (256)", _BRAILLE_BIN)
        )
        self.alpha_entry.pack(side="left", padx=6, ipady=3)
        self.alpha_entry.bind(
            "<Enter>",
            lambda e: self.tip.show(e.x_root, e.y_root, "Active Alphabet", self.alpha_var.get(), self.preview_bytes()),
        )
        self.alpha_entry.bind("<Leave>", lambda _: self.tip.hide())

        self.base_lbl = tk.Label(top, text="Base-256", bg=BG, fg="#60a5fa", font=("Segoe UI", 9, "bold"))
        self.base_lbl.pack(side="left", padx=4)

        self.live_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            top, text="Live", variable=self.live_var, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG, command=self.maybe_live_encode
        ).pack(side="right", padx=6)

        self.comp_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            top, text="Compress", variable=self.comp_var, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG, command=self.maybe_live_encode
        ).pack(side="right", padx=4)

        self.mode_var = tk.StringVar(value="Text")
        mode_menu = tk.OptionMenu(top, self.mode_var, "Text", "Hex", command=lambda _: self.maybe_live_encode())
        mode_menu.config(bg=PANEL, fg=FG, activebackground=BORDER, activeforeground=FG, relief="flat", highlightthickness=0)
        mode_menu["menu"].config(bg=PANEL, fg=FG)
        mode_menu.pack(side="right", padx=2)

        tk.Label(root, text="INPUT (TEXT OR HEX)", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12, pady=(4, 2))
        self.inp = tk.Text(root, height=7, bg=PANEL, fg=FG, insertbackground=FG, relief="flat", padx=8, pady=6, font=INPUT_FONT, undo=True)
        self.inp.pack(fill="both", expand=True, padx=12)
        self.inp.bind("<KeyRelease>", lambda _: self.maybe_live_encode())

        mid = tk.Frame(root, bg=BG)
        mid.pack(fill="x", padx=12, pady=8)

        def make_btn(parent, text, cmd, primary=False, side="left"):
            bg_c = ACCENT if primary else PANEL
            hv_c = ACCENT_HOVER if primary else BORDER
            b = tk.Button(parent, text=text, command=cmd, bg=bg_c, fg=FG, activebackground=hv_c, activeforeground=FG, relief="flat", padx=10, pady=4, cursor="hand2")
            b.pack(side=side, padx=3)

        make_btn(mid, "Encode ↓", self.enc_text, primary=True)
        make_btn(mid, "Encode File ↓", self.enc_file)
        make_btn(mid, "Decode ↑", self.dec_text, primary=True)
        make_btn(mid, "Decode File ↑", self.dec_file)
        make_btn(mid, "🎭 Wrap Decoy", self.wrap_decoy)
        make_btn(mid, "⇅ Swap", self.swap_boxes)
        make_btn(mid, "🖼️ Hide PNG", self.hide_png_ui)
        make_btn(mid, "🔍 Read PNG", self.read_png_ui)
        make_btn(mid, "Clear", self.clear_all)
        make_btn(mid, "Copy Output", self.copy_out, side="right")

        tk.Label(root, text="ENCODED OUTPUT", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12, pady=(2, 2))
        self.out = tk.Text(
            root, height=7, bg=PANEL, fg="#fde047", insertbackground=FG, relief="flat", padx=8, pady=6,
            font=get_font("Binary Braille (256)", _BRAILLE_BIN), undo=True
        )
        self.out.pack(fill="both", expand=True, padx=12)

        self.status = tk.StringVar(value="Ready.")
        tk.Label(root, textvariable=self.status, bg="#09090b", fg=MUTED, anchor="w", padx=12, pady=5, font=("Segoe UI", 9)).pack(fill="x", side="bottom", pady=(8, 0))

        # Password Bar
        pw_bar = tk.Frame(root, bg=BG)
        pw_bar.pack(fill="x", padx=12, pady=(0, 6))
        tk.Label(pw_bar, text="Password (optional):", bg=BG, fg=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.pw_var = tk.StringVar()
        self.pw_entry = tk.Entry(
            pw_bar, textvariable=self.pw_var, show="•", width=26, bg=PANEL, fg=FG,
            insertbackground=FG, relief="flat", font=("Segoe UI", 9)
        )
        self.pw_entry.pack(side="left", padx=6, ipady=3)
        self.pw_entry.bind("<KeyRelease>", lambda _: self.maybe_live_encode())

        self.show_pw = False
        def toggle_pw():
            self.show_pw = not self.show_pw
            self.pw_entry.config(show="" if self.show_pw else "•")
            eye_btn.config(text="Hide" if self.show_pw else "Show")

        eye_btn = tk.Button(
            pw_bar, text="Show", command=toggle_pw, bg=PANEL, fg=MUTED,
            activebackground=BORDER, activeforeground=FG, relief="flat", padx=8, pady=2, cursor="hand2"
        )
        eye_btn.pack(side="left", padx=2)
        tk.Label(pw_bar, text="Tip: Drag & drop files onto Input (encode) or Output (decode)", bg=BG, fg=MUTED, font=("Segoe UI", 8)).pack(side="right")

        self.root.update_idletasks()
        bind_windows_drop(self.inp, self.drop_encode_file)
        bind_windows_drop(self.out, self.drop_decode_file)


    def on_alpha_change(self):
        self.base_lbl.config(text=f"Base-{get_base_size(self.alpha_var.get())}")
        font = get_font(self.preset_var.get(), self.alpha_var.get())
        self.alpha_entry.config(font=font)
        self.out.config(font=font)
        self.maybe_live_encode()

    def maybe_live_encode(self):
        if self.live_var.get():
            self.enc_text(silent=True)

    def preview_bytes(self) -> bytes:
        raw = self.inp.get("1.0", "end-1c").strip()
        if not raw:
            return b"Hello!"
        try:
            return (parse_hex(raw[:48]) if self.mode_var.get() == "Hex" else raw[:24].encode()) or b"Hello!"
        except ValueError:
            return b"Hello!"

    def toggle_picker(self):
        self.tip.hide()
        if self.popup:
            self.close_picker()
            return


        pop = tk.Toplevel(self.root)
        pop.wm_overrideredirect(True)
        pop.wm_attributes("-topmost", True)
        pop.configure(bg=BORDER)
        x = self.preset_btn.winfo_rootx()
        y = self.preset_btn.winfo_rooty() + self.preset_btn.winfo_height() + 4
        pop.wm_geometry(f"+{x}+{y}")
        self.popup = pop

        outer = tk.Frame(pop, bg=BG, padx=6, pady=6)
        outer.pack(fill="both", expand=True, padx=1, pady=1)

        # Search + Sort Toggle Header
        bar = tk.Frame(outer, bg=BG)
        bar.pack(fill="x", pady=(0, 6))

        search_var = tk.StringVar()
        search_entry = tk.Entry(bar, textvariable=search_var, bg=PANEL, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 9))
        search_entry.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 6))

        if not hasattr(self, "sort_mode"):
            self.sort_mode = "type"  # "base" or "type"

        sort_btn = tk.Button(
            bar,
            text="Sort: Base ↓" if self.sort_mode == "base" else "Sort: Type",
            bg=PANEL, fg="#60a5fa", activebackground=BORDER, activeforeground=FG,
            relief="flat", padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        sort_btn.pack(side="right")

        grid_frame = tk.Frame(outer, bg=BG)
        grid_frame.pack(fill="both", expand=True)
        sample = self.preview_bytes()

        def toggle_sort():
            self.sort_mode = "type" if self.sort_mode == "base" else "base"
            sort_btn.config(text="Sort: Base ↓" if self.sort_mode == "base" else "Sort: Type")
            render_items()

        sort_btn.config(command=toggle_sort)

        def add_preset_row(parent, r_idx, col, name, alpha, pad_right=0):
            row = tk.Frame(parent, bg=BG, cursor="hand2")
            row.grid(row=r_idx, column=col, sticky="ew", padx=(0, pad_right))

            ln = tk.Label(row, text=name, bg=BG, fg=FG, anchor="w", width=31, padx=8, pady=2, font=("Segoe UI", 9))
            ln.pack(side="left")

            badge = "I·IV·XLII" if alpha == "ROMAN_4000" else "[HIDDEN]" if is_invisible(alpha) else alpha[:6]
            lg = tk.Label(row, text=badge, bg=BG, fg="#60a5fa", font=get_font(name, alpha, 10), anchor="e", padx=8)
            lg.pack(side="right")

            def enter(e, n=name, a=alpha, widgets=(row, ln, lg)):
                for w in widgets:
                    w.config(bg=PANEL)
                self.tip.show(pop.winfo_rootx() + pop.winfo_width(), e.y_root - 16, n, a, sample)

            def leave(_, widgets=(row, ln, lg)):
                for w in widgets:
                    w.config(bg=BG)

            def click(_, n=name):
                self.apply_preset(n)
                self.close_picker()

            for w in (row, ln, lg):
                w.bind("<Enter>", enter)
                w.bind("<Leave>", leave)
                w.bind("<Button-1>", click)

        def render_items(*_):
            for child in grid_frame.winfo_children():
                child.destroy()
            q = search_var.get().strip().lower()
            items = [(k, v) for k, v in PRESETS.items() if q in k.lower() or q in v[2].lower()]
            if not items:
                tk.Label(grid_frame, text="No matching presets", bg=BG, fg=MUTED, padx=12, pady=8).pack()
                return

            if self.sort_mode == "base":
                cols = 2 if len(items) > 10 else 1
                half = (len(items) + 1) // 2 if cols == 2 else len(items)
                for idx, (name, (alpha, _, _)) in enumerate(items):
                    col, r_idx = (0, idx) if idx < half else (1, idx - half)
                    add_preset_row(grid_frame, r_idx, col, name, alpha, 4 if col == 0 and cols == 2 else 0)
            else:
                # Group into 2 balanced columns by Category
                grouped = []
                for cat in CATEGORY_ORDER:
                    cat_items = [(k, v) for k, v in items if v[2] == cat]
                    if cat_items:
                        grouped.append(("HEADER", cat))
                        for k, v in cat_items:
                            grouped.append(("ITEM", (k, v[0])))

                cols = 2 if len(grouped) > 12 else 1
                half = (len(grouped) + 1) // 2 if cols == 2 else len(grouped)
                # Avoid splitting right after a category header
                if cols == 2 and grouped[half - 1][0] == "HEADER":
                    half -= 1

                for idx, (kind, payload) in enumerate(grouped):
                    col, r_idx = (0, idx) if idx < half else (1, idx - half)
                    pad_r = 6 if col == 0 and cols == 2 else 0
                    if kind == "HEADER":
                        hdr = tk.Label(
                            grid_frame, text=payload.upper(), bg="#09090b", fg="#fbbf24",
                            anchor="w", padx=8, pady=2, font=("Segoe UI", 8, "bold")
                        )
                        hdr.grid(row=r_idx, column=col, sticky="ew", padx=(0, pad_r), pady=(4 if r_idx > 0 else 0, 1))
                    else:
                        add_preset_row(grid_frame, r_idx, col, payload[0], payload[1], pad_r)

        search_var.trace_add("write", render_items)
        render_items()
        search_entry.focus_set()
        pop.bind("<Escape>", lambda _: self.close_picker())
        pop.bind("<FocusOut>", lambda e: self.close_picker() if e.widget not in (pop, search_entry, sort_btn) else None)

        search_var.trace_add("write", render_items)
        render_items()
        search_entry.focus_set()
        pop.bind("<Escape>", lambda _: self.close_picker())
        pop.bind("<FocusOut>", lambda e: self.close_picker() if e.widget not in (pop, search_entry) else None)

    def close_picker(self):
        self.tip.hide()
        if self.popup:
            self.popup.destroy()
            self.popup = None

    def apply_preset(self, name: str):
        self.preset_var.set(name)
        self.alpha_var.set(PRESETS[name][0])

    def show_result(self, data_len: int, res: str):
        self.out.delete("1.0", "end")
        self.out.insert("1.0", res)
        ratio = f" ({len(res)/data_len:.2f} chars/B)" if data_len else ""
        hidden_note = " • [Invisible Payload]" if is_invisible(self.alpha_var.get()) else ""
        babel = " • Fits 3,200 Babel limit!" if len(res) <= 3200 else " • Exceeds 3,200 Babel limit"
        self.status.set(f"Encoded {data_len}B → {len(res)} chars{ratio}{hidden_note}{babel}")

    def _prepare_outbound(self, orig: bytes) -> bytes:
        packed = pack_bytes(orig, self.comp_var.get())
        return encrypt_bytes(packed, self.pw_var.get())

    def _unpack_inbound(self, raw_bytes: bytes) -> tuple[bytes, bool, bool]:
        decrypted, was_enc = decrypt_bytes(raw_bytes, self.pw_var.get())
        data, was_comp = unpack_bytes(decrypted)
        return data, was_comp, was_enc

    def enc_text(self, silent: bool = False):
        try:
            raw = self.inp.get("1.0", "end-1c")
            orig = parse_hex(raw) if self.mode_var.get() == "Hex" else raw.encode("utf-8")
            final_bytes = self._prepare_outbound(orig)
            res = to_base(final_bytes, self.alpha_var.get())
            self.show_result(len(orig), res)
            tags = []
            if self.comp_var.get() and len(final_bytes) < len(orig):
                tags.append("zlib")
            if self.pw_var.get():
                tags.append("encrypted")
            if tags:
                self.status.set(self.status.get() + f" • [{' + '.join(tags)}]")
        except Exception as e:
            if silent:
                self.status.set(f"Waiting for valid input ({e})")
            else:
                messagebox.showerror("Error", str(e))

    def enc_file(self, path: str | None = None):
        path = path or filedialog.askopenfilename()
        if path:
            try:
                with open(path, "rb") as f:
                    orig = f.read()
                final_bytes = self._prepare_outbound(orig)
                self.live_var.set(False)
                self.show_result(len(orig), to_base(final_bytes, self.alpha_var.get()))
                tags = []
                if self.comp_var.get() and len(final_bytes) < len(orig):
                    tags.append("zlib")
                if self.pw_var.get():
                    tags.append("encrypted")
                if tags:
                    self.status.set(self.status.get() + f" • [{' + '.join(tags)}]")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def drop_encode_file(self, path: str):
        self.enc_file(path)

    def drop_decode_file(self, path: str):
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.live_var.set(False)
            self.out.delete("1.0", "end")
            self.out.insert("1.0", content)
            self.dec_text()
        except Exception as e:
            messagebox.showerror("Drop Decode Error", str(e))

    def _clean_payload(self, encoded: str, alpha: str) -> str:
            cleaned = encoded if "\n" in alpha else encoded.rstrip("\r\n")
            if is_invisible(alpha):
                alpha_set = set(alpha)
                extracted = "".join(c for c in cleaned if c in alpha_set)
                if extracted:
                    return extracted
            return cleaned

    def dec_text(self):
        was_live = self.live_var.get()
        self.live_var.set(False)
        try:
            encoded = self.out.get("1.0", "end-1c")
            from_input = False
            if not encoded.strip():
                encoded = self.inp.get("1.0", "end-1c")
                from_input = True

            alpha = self.alpha_var.get()
            payload = self._clean_payload(encoded, alpha)
            data, was_comp, was_enc = self._unpack_inbound(from_base(payload, alpha))
            decoded_str = (
                data.hex() if self.mode_var.get() == "Hex" else data.decode("utf-8", errors="replace")
            )
            if from_input:
                self.out.delete("1.0", "end")
                self.out.insert("1.0", encoded)
            self.inp.delete("1.0", "end")
            self.inp.insert("1.0", decoded_str)
            tags = (["decrypted"] if was_enc else []) + (["zlib"] if was_comp else [])
            suffix = f" [{' + '.join(tags)}]" if tags else ""
            self.status.set(f"Decoded {len(data)}B{suffix}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            self.live_var.set(was_live)

    def dec_file(self):
        was_live = self.live_var.get()
        self.live_var.set(False)
        try:
            encoded = self.out.get("1.0", "end-1c")
            alpha = self.alpha_var.get()
            payload = self._clean_payload(encoded, alpha)
            data, was_comp, was_enc = self._unpack_inbound(from_base(payload, alpha))
            ext = guess_extension(data)
            if path := filedialog.asksaveasfilename(
                defaultextension=ext,
                initialfile=f"decoded{ext}",
                filetypes=[(f"{ext.upper()} File", f"*{ext}"), ("All Files", "*.*")],
            ):
                with open(path, "wb") as f:
                    f.write(data)
                tags = (["decrypted"] if was_enc else []) + (["zlib"] if was_comp else [])
                suffix = f" [{' + '.join(tags)}]" if tags else ""
                self.status.set(f"Saved {len(data)}B as {ext}{suffix}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            self.live_var.set(was_live)


    def wrap_decoy(self):
        payload = self.out.get("1.0", "end-1c")
        if not payload:
            messagebox.showinfo("Wrap Decoy", "Encode a message first so there is a payload to hide.")
            return

        if not is_invisible(self.alpha_var.get()):
            self.apply_preset("Invisible Variation Selectors (256)")
            self.enc_text(silent=True)
            payload = self.out.get("1.0", "end-1c")

        decoys = [
            "Hey, just checking in on our plans for later!",
            "Did you see that article I sent you earlier?",
            "Let me know when you're free to catch up.",
            "Sounds good to me, talk to you soon!",
            "Quick reminder about tomorrow's schedule.",
        ]
        cover = simpledialog.askstring(
            "Wrap in Decoy Text",
            "Enter cover text (payload hides invisibly inside it):",
            initialvalue=random.choice(decoys),
            parent=self.root,
        )
        if not cover:
            return

        if self.alpha_var.get() == _STEALTH_SPACE_8:
            words = cover.split(" ")
            if len(words) < 2:
                words = [cover, ""]
            gaps = len(words) - 1
            chunk_size = max(1, (len(payload) + gaps - 1) // gaps)
            chunks = [payload[i : i + chunk_size] for i in range(0, len(payload), chunk_size)]
            wrapped = "".join(
                w + (chunks[i] if i < len(chunks) else " ")
                for i, w in enumerate(words[:-1])
            ) + words[-1]
        else:
            parts = cover.split(" ", 1)
            wrapped = f"{parts[0]}{payload} {parts[1]}" if len(parts) == 2 else f"{cover}{payload}"

        self.live_var.set(False)
        self.out.delete("1.0", "end")
        self.out.insert("1.0", wrapped)
        self.root.clipboard_clear()
        self.root.clipboard_append(wrapped)
        self.status.set(f"Wrapped {len(payload)} hidden chars inside decoy text & copied!")

    def swap_boxes(self):
        self.live_var.set(False)
        a, b = self.inp.get("1.0", "end-1c"), self.out.get("1.0", "end-1c")
        self.inp.delete("1.0", "end")
        self.inp.insert("1.0", b)
        self.out.delete("1.0", "end")
        self.out.insert("1.0", a)
        self.status.set("Swapped Input & Output (Live mode paused).")

    def clear_all(self):
        self.inp.delete("1.0", "end")
        self.out.delete("1.0", "end")
        self.status.set("Cleared.")

    def copy_out(self):
        text = self.out.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.set(f"Copied {len(text)} chars to clipboard.")
    def hide_png_ui(self):
        try:
            raw = self.inp.get("1.0", "end-1c")
            if not raw:
                src_path = filedialog.askopenfilename(title="Select Secret File to Hide in Image")
                if not src_path:
                    return
                with open(src_path, "rb") as f:
                    orig = f.read()
            else:
                orig = parse_hex(raw) if self.mode_var.get() == "Hex" else raw.encode("utf-8")

            final_bytes = self._prepare_outbound(orig)
            cover_path = filedialog.askopenfilename(
                title="Select Cover Image",
                filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ("All Files", "*.*")],
            )
            if not cover_path:
                return

            out_path = filedialog.asksaveasfilename(
                title="Save Stego PNG As",
                defaultextension=".png",
                initialfile="stego_output.png",
                filetypes=[("PNG Image", "*.png")],
            )
            if not out_path:
                return

            used, cap = hide_in_png(cover_path, out_path, final_bytes)
            self.status.set(f"Hid {used:,}B / {cap:,}B capacity inside {os.path.basename(out_path)}!")
        except Exception as e:
            messagebox.showerror("Hide in PNG Error", str(e))

    def read_png_ui(self):
        was_live = self.live_var.get()
        self.live_var.set(False)
        try:
            img_path = filedialog.askopenfilename(
                title="Select Stego PNG to Extract",
                filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
            )
            if not img_path:
                return

            raw_extracted = extract_from_png(img_path)
            data, was_comp, was_enc = self._unpack_inbound(raw_extracted)
            ext = guess_extension(data)

            if ext in (".txt", ".py", ".json", ".html") and len(data) <= 50_000 and self.mode_var.get() != "Hex":
                self.inp.delete("1.0", "end")
                self.inp.insert("1.0", data.decode("utf-8"))
                self.status.set(f"Extracted {len(data):,}B text from PNG!")
            else:
                save_path = filedialog.asksaveasfilename(
                    title="Save Extracted File",
                    defaultextension=ext,
                    initialfile=f"extracted{ext}",
                    filetypes=[(f"{ext.upper()} File", f"*{ext}"), ("All Files", "*.*")],
                )
                if save_path:
                    with open(save_path, "wb") as f:
                        f.write(data)
                    self.status.set(f"Extracted & saved {len(data):,}B as {ext}!")
        except Exception as e:
            messagebox.showerror("Read PNG Error", str(e))
        finally:
            self.live_var.set(was_live)



if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
