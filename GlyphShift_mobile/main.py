import hashlib
import os
import random
import secrets
import zlib
import flet as ft
from PIL import Image

# --- Alphabets & Presets ---
def _seq(start: int, count: int, skip: set[int] = frozenset()) -> str:
    return "".join(chr(cp) for cp in range(start, start + count) if cp not in skip)

_WEIGHTS = [0x40, 0x80, 0x04, 0x20, 0x02, 0x10, 0x01, 0x08]
_BRAILLE_BIN = "".join(chr(0x2800 + sum(_WEIGHTS[b] for b in range(8) if (i >> b) & 1)) for i in range(256))
_BRAILLE_UNI = _seq(0x2800, 256)
_INVIS_VS_16 = _seq(0xFE00, 16)
_INVIS_VS_256 = _INVIS_VS_16 + _seq(0xE0100, 240)
_INVIS_TAGS_95 = _seq(0xE0020, 95)
_INVIS_ZW_8 = "\u200b\u200c\u200d\u2060\u2061\u2062\u2063\u2064"
_INVIS_ZW_4 = "\u200b\u200c\u200d\ufeff"
_STEALTH_SPACE_8 = "\u2002\u2003\u2004\u2005\u2006\u2008\u2009\u200a"

# Format: "Preset Name": (alphabet_string, category)
PRESET_DEFS: dict[str, tuple[str, str]] = {
    # Invisible
    "Invisible Variation Selectors (256)": (_INVIS_VS_256, "Invisible"),
    "Invisible Unicode Tags (95)": (_INVIS_TAGS_95, "Invisible"),
    "Invisible Variation Selectors (16)": (_INVIS_VS_16, "Invisible"),
    "Invisible Zero-Width + Math (8)": (_INVIS_ZW_8, "Invisible"),
    "Stealth Whitespace (8)": (_STEALTH_SPACE_8, "Invisible"),
    "Invisible Zero-Width (4)": (_INVIS_ZW_4, "Invisible"),
    # Ultra-Dense & Braille
    "CJK Giga-Dense (16384)": (_seq(0x4E00, 16384), "Ultra-Dense & Braille"),
    "Korean Hangul Dense (8192)": (_seq(0xAC00, 8192), "Ultra-Dense & Braille"),
    "CJK Ultra-Dense (4096)": (_seq(0x4E00, 4096), "Ultra-Dense & Braille"),
    "Yi Syllables (1024)": (_seq(0xA000, 1024), "Ultra-Dense & Braille"),
    "Canadian Syllabics (512)": (_seq(0x1400, 512), "Ultra-Dense & Braille"),
    "Accidental Base-257 (+space)": (_BRAILLE_UNI + " ", "Ultra-Dense & Braille"),
    "Binary Braille (256)": (_BRAILLE_BIN, "Ultra-Dense & Braille"),
    "Unicode Braille (256)": (_BRAILLE_UNI, "Ultra-Dense & Braille"),
    "CJK Unified (256)": (_seq(0x4E00, 256), "Ultra-Dense & Braille"),
    "Braille No-Blank (255)": (_BRAILLE_BIN[1:], "Ultra-Dense & Braille"),
    # Numerals & Standard
    "Base85 / Ascii85": ("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~", "Numerals & Standard"),
    "Base64 Standard": ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", "Numerals & Standard"),
    "Base-29 Default": ("abcdefghijklmnopqrstuvwxyz ,.", "Numerals & Standard"),
    "Unicode Roman Numerals (16)": ("ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩⅪⅫⅬⅭⅮⅯ", "Numerals & Standard"),
    "Hex (16)": ("0123456789ABCDEF", "Numerals & Standard"),
    "Binary (2)": ("01", "Numerals & Standard"),
    # Ancient & Historic
    "Egyptian Hieroglyphs (256)": (_seq(0x13000, 256), "Ancient & Historic"),
    "Cuneiform Tablets (256)": (_seq(0x12000, 256), "Ancient & Historic"),
    "Linear B Syllabary (88)": (_seq(0x10000, 88), "Ancient & Historic"),
    "Cypriot Syllabary (55)": (_seq(0x10800, 57, {0x10806, 0x10807, 0x10809, 0x10836}), "Ancient & Historic"),
    "Glagolitic Slavic (47)": (_seq(0x2C00, 47), "Ancient & Historic"),
    "Old Persian Cuneiform (42)": (_seq(0x103A0, 48, {0x103C4, 0x103C5, 0x103C6, 0x103C7}), "Ancient & Historic"),
    "Ogham Irish Tree Script (29)": (_seq(0x1680, 29), "Ancient & Historic"),
    "Gothic Alphabet (27)": (_seq(0x10330, 27), "Ancient & Historic"),
    "Elder Futhark Runes (24)": (_seq(0x16A0, 24), "Ancient & Historic"),
    "Phoenician Abjad (22)": (_seq(0x10900, 22), "Ancient & Historic"),
    "Imperial Aramaic Abjad (22)": (_seq(0x10840, 22), "Ancient & Historic"),
    # Phonetic & World
    "IPA Phonetic Extensions (96)": (_seq(0x0250, 96), "Phonetic & World"),
    "IPA Vowels & Consonants (64)": (_seq(0x0250, 64), "Phonetic & World"),
    "Shavian Phonetic (48)": (_seq(0x10450, 48), "Phonetic & World"),
    "Devanagari Sanskrit (46)": (_seq(0x0905, 53, {0x090D, 0x090E, 0x0911, 0x0912, 0x0929, 0x0931, 0x0934}), "Phonetic & World"),
    "N'Ko West African (31)": (_seq(0x07CA, 31), "Phonetic & World"),
    # Symbols & Misc
    "Math Operators (256)": (_seq(0x2200, 256), "Symbols & Misc"),
    "Geometric Shapes & Arrows (256)": (_seq(0x25A0, 96) + _seq(0x2190, 112) + _seq(0x2B00, 48), "Symbols & Misc"),
    "I Ching Hexagrams (64)": (_seq(0x4DC0, 64), "Symbols & Misc"),
    "Domino Tiles (64)": (_seq(0x1F030, 64), "Symbols & Misc"),
    "Alchemical Symbols (64)": (_seq(0x1F700, 64), "Symbols & Misc"),
    "Box-Drawing Maze (64)": (_seq(0x2500, 64), "Symbols & Misc"),
    "True Wingdings / Dingbats (64)": (_seq(0x2701, 64), "Symbols & Misc"),
    "Emoji Base64 (64)": ("😀😁😂🤣😃😄😅😆😉😊😋😎😍😘🥰😗😙😚🙂🤗🤩🤔🤨😐😑😶🙄😏😣😥😮🤐😯😪😫🥱😴😌😛😜😝🤤😒😓😔😕🙃🤑😲☹🙁😖😞😟😤😢😭😦😧😨😩🤯😬😰😱🥵🥶", "Symbols & Misc"),
    "Playing Cards Deck (52)": ("".join(chr(0x1F0A0 + s * 16 + r) for s in range(4) for r in (*range(1, 12), 13, 14)), "Symbols & Misc"),
    "Mahjong Tiles (44)": (_seq(0x1F000, 44), "Symbols & Misc"),
    "Cursed Base32 (32)": ("ඞ👽👾🗿💀🤡🔥💩👀🧠🦴🦷👁👄👅🫀🫁🦠🛸🦖🦈🐙🦀🐝🍄🌶🥑🥨🧀🍕🌮🍩", "Symbols & Misc"),
    "Chess & Checkers (16)": ("♔♕♖♗♘♙♚♛♜♝♞♟⛀⛁⛂⛃", "Symbols & Misc"),
    "Weather & Sky (16)": ("☀☁☂☃☄★☆☉☊☋☌☍☔☕⛄⛅", "Symbols & Misc"),
    "Zodiac & Planets (12)": ("♈♉♊♋♌♍♎♏♐♑♒♓", "Symbols & Misc"),
    "Moon Phases (8)": ("🌑🌒🌓🌔🌕🌖🌗🌘", "Symbols & Misc"),
    "Musical Notes Basic (7)": ("♩♪♫♬♭♮♯", "Symbols & Misc"),
    "Poker Dice Cards (6)": ("🂡🂮🂭🂫🂪🂩", "Symbols & Misc"),
    "Dice (6)": ("⚀⚁⚂⚃⚄⚅", "Symbols & Misc"),
    "DNA Nucleotides (4)": ("ACGT", "Symbols & Misc"),
}

CATEGORIES = [
    "All",
    "Invisible",
    "Ultra-Dense & Braille",
    "Numerals & Standard",
    "Ancient & Historic",
    "Phonetic & World",
    "Symbols & Misc",
]

PRESETS: dict[str, str] = {k: v[0] for k, v in PRESET_DEFS.items()}


_ZLIB_MAGIC = b"\x89Z"
_ENC_MAGIC = b"\x89E"
_IMG_MAGIC = b"\x89P"

def is_invisible(alpha: str) -> bool:
    return bool(alpha) and all(
        not c.isprintable() or (0xFE00 <= ord(c) <= 0xFE0F) or (0xE0000 <= ord(c) <= 0xE01EF)
        or (0x2000 <= ord(c) <= 0x200F) or (0x2060 <= ord(c) <= 0x2064) or c == "\ufeff"
        for c in alpha
    )

def pack_bytes(data: bytes, compress: bool) -> bytes:
    if not data or not compress:
        return data
    comp = zlib.compress(data, level=9)
    return (_ZLIB_MAGIC + comp) if len(comp) + 2 < len(data) else data

def unpack_bytes(data: bytes) -> tuple[bytes, bool]:
    if data.startswith(_ZLIB_MAGIC):
        try:
            return zlib.decompress(data[2:]), True
        except zlib.error:
            pass
    return data, False

def encrypt_bytes(data: bytes, password: str) -> bytes:
    if not data or not password:
        return data
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000, dklen=32)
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
        raise ValueError("Payload is encrypted—enter password first.")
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

def to_base(data: bytes, alpha: str) -> str:
    if not data:
        return ""
    base = len(alpha)
    if base == 256:
        return "".join(alpha[b] for b in data)
    zeros = len(data) - len(data.lstrip(b"\x00"))
    num = int.from_bytes(data, "big")
    digits = []
    while num > 0:
        num, rem = divmod(num, base)
        digits.append(alpha[rem])
    return (alpha[0] * zeros) + "".join(reversed(digits))

def from_base(text: str, alpha: str) -> bytes:
    if not text:
        return b""
    base = len(alpha)
    lookup = {ch: i for i, ch in enumerate(alpha)}
    if base == 256:
        try:
            return bytes(lookup[ch] for ch in text)
        except KeyError as e:
            raise ValueError(f"Invalid character: {e.args[0]!r}")
    zeros = 0
    for ch in text:
        if ch == alpha[0]:
            zeros += 1
        else:
            break
    num = 0
    for ch in text:
        if ch not in lookup:
            raise ValueError(f"Invalid character: {ch!r}")
        num = num * base + lookup[ch]
    body = b"" if num == 0 else num.to_bytes((num.bit_length() + 7) // 8, "big")
    return (b"\x00" * zeros) + body

def guess_extension(data: bytes) -> str:
    for magic, ext in [
        (b"\xff\xd8\xff", ".jpg"), (b"\x89PNG\r\n\x1a\n", ".png"), (b"GIF8", ".gif"),
        (b"%PDF", ".pdf"), (b"7z\xbc\xaf\x27\x1c", ".7z"), (b"PK\x03\x04", ".zip"),
        (b"ID3", ".mp3"), (b"OggS", ".ogg"),
    ]:
        if data.startswith(magic):
            return ext
    try:
        txt = data.decode("utf-8").lstrip()
        if any(k in txt[:200] for k in ("import ", "def ", "class ")):
            return ".py"
        return ".txt"
    except UnicodeDecodeError:
        return ".bin"

def hide_in_png(cover_path: str, out_path: str, payload: bytes) -> tuple[int, int]:
    img = Image.open(cover_path).convert("RGB")
    w, h = img.size
    header = _IMG_MAGIC + len(payload).to_bytes(4, "big")
    blob = header + payload
    total_bits = len(blob) * 8
    capacity_bits = w * h * 3
    if total_bits > capacity_bits:
        raise ValueError(f"Image too small! Max {(capacity_bits // 8) - 6:,}B.")
    pixels = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
    bit_idx = 0
    new_pixels = []
    for r, g, b in pixels:
        if bit_idx < total_bits:
            rgb = [r, g, b]
            for ch in range(3):
                if bit_idx < total_bits:
                    bit = (blob[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1
                    rgb[ch] = (rgb[ch] & 0xFE) | bit
                    bit_idx += 1
            new_pixels.append(tuple(rgb))
        else:
            new_pixels.append((r, g, b))
    out_img = Image.new("RGB", (w, h))
    out_img.putdata(new_pixels)
    out_img.save(out_path, format="PNG")
    return len(payload), (capacity_bits // 8) - 6

def extract_from_png(img_path: str) -> bytes:
    img = Image.open(img_path).convert("RGB")
    pixels = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
    if len(pixels) * 3 < 48:
        raise ValueError("No hidden payload found.")
    def read_bytes(start_bit: int, count: int) -> bytes:
        out = bytearray(count)
        for i in range(count * 8):
            px_idx, ch = divmod(start_bit + i, 3)
            out[i >> 3] |= (pixels[px_idx][ch] & 1) << (7 - (i & 7))
        return bytes(out)
    header = read_bytes(0, 6)
    if not header.startswith(_IMG_MAGIC):
        raise ValueError("No hidden Babel payload in this PNG.")
    length = int.from_bytes(header[2:6], "big")
    return read_bytes(48, length)
def main(page: ft.Page):
    page.title = "Babel Converter"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#18181b"
    page.padding = ft.Padding.only(left=14, right=14, top=32, bottom=14)
    page.scroll = ft.ScrollMode.AUTO

    state = {"busy": False}

    cat_dd = ft.Dropdown(
        label="Category",
        value="All",
        options=[ft.dropdown.Option(c) for c in CATEGORIES],
        width=165,
    )
    preset_dd = ft.Dropdown(
        label="Preset",
        value="Binary Braille (256)",
        options=[ft.dropdown.Option(k) for k in PRESETS],
        expand=True,
    )

    def on_cat_change(e):
        sel = cat_dd.value
        filtered = [k for k, (_, cat) in PRESET_DEFS.items() if sel == "All" or cat == sel]
        preset_dd.options = [ft.dropdown.Option(k) for k in filtered]
        if preset_dd.value not in filtered and filtered:
            preset_dd.value = filtered[0]
        preset_dd.update()
        if live_sw.value:
            encode(silent=True)
        page.update()

    cat_dd.on_select = on_cat_change


    pw_tf = ft.TextField(label="Password (optional)", password=True, can_reveal_password=True, expand=True)
    comp_sw = ft.Switch(label="Compress", value=False)
    hex_sw = ft.Switch(label="Hex", value=False)
    live_sw = ft.Switch(label="Live", value=True)

    inp = ft.TextField(label="Input (Text or Hex)", multiline=True, min_lines=4, max_lines=6)
    out = ft.TextField(label="Encoded Output", multiline=True, min_lines=4, max_lines=6, text_style=ft.TextStyle(color="#fde047"))
    status = ft.Text("Ready.", size=12, color=ft.Colors.GREY_400)

    def set_status(msg: str):
        status.value = msg
        page.update()

    def outbound(orig: bytes) -> bytes:
        return encrypt_bytes(pack_bytes(orig, comp_sw.value), pw_tf.value or "")

    def inbound(raw_b: bytes) -> tuple[bytes, bool, bool]:
        dec, was_enc = decrypt_bytes(raw_b, pw_tf.value or "")
        data, was_comp = unpack_bytes(dec)
        return data, was_comp, was_enc

    def encode(_=None, silent=False):
        try:
            raw = inp.value or ""
            orig = bytes.fromhex("".join(raw.split())) if hex_sw.value else raw.encode("utf-8")
            packed = outbound(orig)
            res = to_base(packed, PRESETS[preset_dd.value])
            out.value = res
            set_status(f"Encoded {len(orig)}B → {len(res)} chars")
        except Exception as ex:
            if not silent:
                set_status(f"Error: {ex}")

    def decode(_=None):
        try:
            alpha = PRESETS[preset_dd.value]
            raw = (out.value or inp.value or "").rstrip("\r\n")
            if is_invisible(alpha):
                s = set(alpha)
                ext_chars = "".join(c for c in raw if c in s)
                if ext_chars:
                    raw = ext_chars
            data, was_comp, was_enc = inbound(from_base(raw, alpha))
            inp.value = data.hex() if hex_sw.value else data.decode("utf-8", errors="replace")
            tags = (["decrypted"] if was_enc else []) + (["zlib"] if was_comp else [])
            set_status(f"Decoded {len(data)}B" + (f" [{' + '.join(tags)}]" if tags else ""))
        except Exception as ex:
            set_status(f"Error: {ex}")

    async def wrap_decoy(_=None):
        alpha = PRESETS[preset_dd.value]
        if not is_invisible(alpha):
            preset_dd.value = "Invisible Variation Selectors (256)"
            encode()
        payload = out.value or ""
        if not payload:
            set_status("Encode something first!")
            return
        cover = random.choice([
            "Hey, just checking in on our plans for later!",
            "Did you see that article I sent you earlier?",
            "Let me know when you're free to catch up.",
        ])
        parts = cover.split(" ", 1)
        out.value = f"{parts[0]}{payload} {parts[1]}"
        await ft.Clipboard().set(out.value)
        set_status(f"Wrapped {len(payload)} hidden chars & copied!")

    def swap(_=None):
        live_sw.value = False
        inp.value, out.value = out.value, inp.value
        set_status("Swapped Input & Output.")

    async def copy_out(_=None):
        await ft.Clipboard().set(out.value or "")
        set_status(f"Copied {len(out.value or '')} chars.")

    # --- Async File & Stego PNG Pickers (Android + Desktop compatible) ---
    file_picker = ft.FilePicker()
    page.services.append(file_picker)

    async def pick_enc_file(_):
        if state["busy"]:
            return
        state["busy"] = True
        try:
            files = await file_picker.pick_files(allow_multiple=False)
            if files and files[0].path:
                with open(files[0].path, "rb") as f:
                    orig = f.read()
                live_sw.value = False
                res = to_base(outbound(orig), PRESETS[preset_dd.value])
                out.value = res
                set_status(f"Encoded file ({len(orig)}B → {len(res)} chars)")
        except Exception as ex:
            set_status(f"File Error: {ex}")
        finally:
            state["busy"] = False

    async def trigger_dec_file(_):
        if state["busy"]:
            return
        state["busy"] = True
        try:
            alpha = PRESETS[preset_dd.value]
            raw = (out.value or inp.value or "").rstrip("\r\n")
            data, _, _ = inbound(from_base(raw, alpha))
            ext = guess_extension(data)
            saved = await file_picker.save_file(file_name=f"decoded{ext}", src_bytes=data)
            if saved:
                set_status(f"Saved {len(data)}B as {ext}!")
        except Exception as ex:
            set_status(f"Save Error: {ex}")
        finally:
            state["busy"] = False

    async def trigger_hide_png(_):
        if state["busy"]:
            return
        state["busy"] = True
        try:
            raw = inp.value or ""
            if not raw:
                set_status("Type text in Input first to hide in a PNG!")
                return
            orig = bytes.fromhex("".join(raw.split())) if hex_sw.value else raw.encode("utf-8")
            payload = outbound(orig)
            files = await file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)
            if not files or not files[0].path:
                return
            import io
            tmp_buf = io.BytesIO()
            # Generate PNG bytes in memory so Android save_file writes it directly
            img = Image.open(files[0].path).convert("RGB")
            w, h = img.size
            header = _IMG_MAGIC + len(payload).to_bytes(4, "big")
            blob = header + payload
            total_bits = len(blob) * 8
            if total_bits > w * h * 3:
                raise ValueError(f"Image too small! Max {(w * h * 3 // 8) - 6:,}B.")
            pixels = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
            bit_idx = 0
            new_pixels = []
            for r, g, b in pixels:
                if bit_idx < total_bits:
                    rgb = [r, g, b]
                    for ch in range(3):
                        if bit_idx < total_bits:
                            bit = (blob[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1
                            rgb[ch] = (rgb[ch] & 0xFE) | bit
                            bit_idx += 1
                    new_pixels.append(tuple(rgb))
                else:
                    new_pixels.append((r, g, b))
            out_img = Image.new("RGB", (w, h))
            out_img.putdata(new_pixels)
            out_img.save(tmp_buf, format="PNG")
            stego_bytes = tmp_buf.getvalue()

            saved = await file_picker.save_file(file_name="stego_output.png", src_bytes=stego_bytes)
            if saved:
                set_status(f"Hid {len(payload):,}B inside stego PNG!")
        except Exception as ex:
            set_status(f"PNG Error: {ex}")
        finally:
            state["busy"] = False

    async def trigger_read_png(_):
        if state["busy"]:
            return
        state["busy"] = True
        try:
            files = await file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)
            if not files or not files[0].path:
                return
            data, was_comp, was_enc = inbound(extract_from_png(files[0].path))
            ext = guess_extension(data)
            if ext in (".txt", ".py") and len(data) <= 50_000 and not hex_sw.value:
                inp.value = data.decode("utf-8")
                set_status(f"Extracted {len(data):,}B text from PNG!")
            else:
                saved = await file_picker.save_file(file_name=f"extracted{ext}", src_bytes=data)
                if saved:
                    set_status(f"Extracted & saved {len(data):,}B as {ext}!")
        except Exception as ex:
            set_status(f"Read PNG Error: {ex}")
        finally:
            state["busy"] = False

    preset_dd.on_select = lambda _: encode(silent=True) if live_sw.value else None
    inp.on_change = lambda _: encode(silent=True) if live_sw.value else None

    page.add(
        ft.Row([cat_dd, preset_dd]),
        ft.Row([pw_tf]),
        ft.Row([comp_sw, hex_sw, live_sw], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        inp,
        ft.Row([
            ft.Button("Encode ↓", on_click=encode),
            ft.Button("Decode ↑", on_click=decode),
            ft.OutlinedButton("🎭 Decoy", on_click=wrap_decoy),
            ft.OutlinedButton("🖼️ Hide PNG", on_click=trigger_hide_png),
            ft.OutlinedButton("🔍 Read PNG", on_click=trigger_read_png),
            ft.OutlinedButton("Enc File", on_click=pick_enc_file),
            ft.OutlinedButton("Dec File", on_click=trigger_dec_file),
            ft.OutlinedButton("⇅ Swap", on_click=swap),
            ft.OutlinedButton("Copy", on_click=copy_out),
        ], wrap=True),
        out,
        status,
    )

ft.run(main)
