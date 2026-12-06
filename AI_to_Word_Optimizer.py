import win32clipboard
import re
import tkinter as tk
import html
from tkinter import ttk, scrolledtext

try:
    import latex2mathml.converter
except ImportError:
    import sys
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Error",
        "Required libraries not found!\nPlease run: pip install latex2mathml pywin32",
    )
    sys.exit()


CF_UNICODETEXT = 13

# الگوی تشخیص فرمول در متن ساده: $$..$$ ، \[..\] ، \(..\) و $..$
MATH_RE = re.compile(
    r"\$\$(.+?)\$\$"
    r"|\\\[(.+?)\\\]"
    r"|\\\((.+?)\\\)"
    r"|(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$",
    re.DOTALL,
)

# تشخیص نشانه‌های Markdown: تیتر، bold، یا سطر جدول
MD_HINT_RE = re.compile(r"^\s*#{1,6}\s|\*\*|^\s*\|.*\|\s*$", re.MULTILINE)

# سطر جداکننده‌ی جدول مثل |---|:---:|
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")

# سطر جدول با جداکننده Tab (کپی از جدول واقعی)
TAB_ROW_RE = re.compile(r"^[^\t]*\t[^\t]*(\t[^\t]*)*$")

RLM = "\u200f"  # نشانهٔ نامرئی راست‌به‌چپ
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")

# یک «تکه لاتین»: کلمه/عدد/واحد، با فاصله یا . _ - / · × میان اجزا
_W = r"[A-Za-z0-9Ωµμ°²³⁻¹%]+"
LATIN_RE = re.compile(_W + r"(?:(?:[._\-/·×]|\s)" + _W + r")*")


def generate_windows_html(html_fragment):
    """Reconstructs the Windows Clipboard HTML format headers"""
    header = (
        "Version:0.9\r\n"
        "StartHTML:{:010d}\r\n"
        "EndHTML:{:010d}\r\n"
        "StartFragment:{:010d}\r\n"
        "EndFragment:{:010d}\r\n"
    )
    prefix = "<html>\r\n<body>\r\n<!--StartFragment-->\r\n"
    suffix = "\r\n<!--EndFragment-->\r\n</body>\r\n</html>"

    dummy_header = header.format(0, 0, 0, 0)

    start_html = len(dummy_header.encode("utf-8"))
    start_fragment = start_html + len(prefix.encode("utf-8"))
    end_fragment = start_fragment + len(html_fragment.encode("utf-8"))
    end_html = end_fragment + len(suffix.encode("utf-8"))

    actual_header = header.format(start_html, end_html, start_fragment, end_fragment)
    return (actual_header + prefix + html_fragment + suffix).encode("utf-8")


def _inline(text, slots, rtl):
    """escape، علامت‌گذاری جهت، bold، کد درون‌خطی و برگرداندن فرمول‌ها"""
    out = []
    for tok in re.split(r"(\x00\d+\x00)", text):
        m = re.fullmatch(r"\x00(\d+)\x00", tok)
        if m:
            mathml = slots[int(m.group(1))]
            out.append(RLM + mathml + RLM if rtl else mathml)
        elif rtl:
            last = 0
            for mm in LATIN_RE.finditer(tok):
                out.append(html.escape(tok[last:mm.start()]))
                out.append(html.escape(mm.group(0)) + RLM)
                last = mm.end()
            out.append(html.escape(tok[last:]))
        else:
            out.append(html.escape(tok))

    s = "".join(out)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def _el(tag, text, slots, extra=""):
    """یک عنصر HTML با جهت صریح (rtl اگر متن فارسی دارد)"""
    rtl = bool(ARABIC_RE.search(text))
    d = "rtl" if rtl else "ltr"
    return f'<{tag} dir="{d}" {extra}>{_inline(text, slots, rtl)}</{tag}>'


def _split_row(line):
    """یک سطر جدول Markdown را به لیست سلول‌ها تبدیل می‌کند"""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def markdown_to_html(text):
    """متن Markdown را به HTML تبدیل می‌کند: جدول، تیتر، لیست، bold و فرمول"""
    slots = []
    formulas = []

    # ه + همزهٔ ترکیبی را به نویسهٔ یکپارچهٔ «ۀ» تبدیل می‌کنیم
    text = text.replace("\u0647\u0654", "\u06c0").replace("\u0654", "")

    def math_repl(m):
        latex = next(g for g in m.groups() if g is not None).strip()
        is_display = m.group(1) is not None or m.group(2) is not None
        try:
            slots.append(
                latex2mathml.converter.convert(
                    latex, display="block" if is_display else "inline"
                )
            )
            formulas.append(latex)
        except Exception:
            slots.append(html.escape(m.group(0)))
        return f"\x00{len(slots) - 1}\x00"

    # فرمول‌ها اول جایگزین می‌شوند تا ساختار خط‌ها و | های جدول خراب نشود
    text = MATH_RE.sub(math_repl, text.replace("\r\n", "\n"))

    out = []
    lines = text.split("\n")
    i = 0
    in_list = False

    while i < len(lines):
        stripped = lines[i].strip()
        bullet = re.match(r"^[-*•]\s+(.*)$", stripped)
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)

        # اگر لیست تمام شده، برچسب بستن را بگذار
        if in_list and not bullet:
            out.append("</ul>")
            in_list = False

        if not stripped:
            i += 1

        elif (
            "|" in stripped
            and i + 1 < len(lines)
            and TABLE_SEP_RE.match(lines[i + 1].strip())
        ):
            header = _split_row(stripped)
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i]:
                rows.append(_split_row(lines[i]))
                i += 1

            tdir = "rtl" if ARABIC_RE.search(" ".join(header)) else "ltr"
            out.append(
                f'<table dir="{tdir}" border="1" style="border-collapse:collapse">'
            )
            out.append(
                "<tr>"
                + "".join(
                    _el("th", c, slots, 'style="padding:6px;background:#eeeeee"')
                    for c in header
                )
                + "</tr>"
            )
            for row in rows:
                out.append(
                    "<tr>"
                    + "".join(_el("td", c, slots, 'style="padding:6px"') for c in row)
                    + "</tr>"
                )
            out.append("</table>")

        elif (
            TAB_ROW_RE.match(lines[i])
            and i + 1 < len(lines)
            and TAB_ROW_RE.match(lines[i + 1])
        ):
            # جدول با جداکنندهٔ Tab (کپی از جدول واقعی)
            rows = []
            while i < len(lines) and TAB_ROW_RE.match(lines[i]):
                rows.append([c.strip() for c in lines[i].split("\t")])
                i += 1

            tdir = "rtl" if ARABIC_RE.search(" ".join(rows[0])) else "ltr"
            out.append(
                f'<table dir="{tdir}" border="1" style="border-collapse:collapse">'
            )
            for r, row in enumerate(rows):
                tag = "th" if r == 0 else "td"
                style = (
                    'style="padding:6px;background:#eeeeee"'
                    if r == 0
                    else 'style="padding:6px"'
                )
                out.append(
                    "<tr>" + "".join(_el(tag, c, slots, style) for c in row) + "</tr>"
                )
            out.append("</table>")

        elif heading:
            level = len(heading.group(1))
            out.append(_el(f"h{level}", heading.group(2), slots))
            i += 1

        elif bullet:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(_el("li", bullet.group(1), slots))
            i += 1

        elif re.match(r"^(-{3,}|\*{3,})$", stripped):
            out.append("<hr>")
            i += 1

        else:
            out.append(_el("p", stripped, slots))
            i += 1

    if in_list:
        out.append("</ul>")

    return "".join(out), formulas


def _convert_plain_text(html_fmt):
    """متن Markdown کلیپ‌بورد را تبدیل می‌کند. کلیپ‌بورد باید از قبل باز باشد"""
    if not win32clipboard.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return False, "No text found in clipboard.", ""

    text = win32clipboard.GetClipboardData(CF_UNICODETEXT)
    if not (MATH_RE.search(text) or MD_HINT_RE.search(text)):
        return False, "No math formulas detected.", ""

    fragment, formulas = markdown_to_html(text)

    win32clipboard.EmptyClipboard()
    # HTML برای Word و متن ساده برای برنامه‌های دیگر
    win32clipboard.SetClipboardData(html_fmt, generate_windows_html(fragment))
    win32clipboard.SetClipboardData(CF_UNICODETEXT, text)

    preview_text = f"Converted Formulas ({len(formulas)}):\n" + "-" * 35 + "\n"
    preview_text += "\n\n".join(formulas)
    return True, f"Success! {len(formulas)} formulas optimized.", preview_text


def _convert_html_dollars(html_fmt, html_str):
    """فرمول‌های $..$ داخل HTML موجود را به MathML می‌برد و بقیهٔ ساختار (جدول) را نگه می‌دارد"""
    match = re.search(
        r"<!--StartFragment-->(.*?)<!--EndFragment-->",
        html_str,
        re.DOTALL | re.IGNORECASE,
    )
    if not match:
        return False, "No math formulas detected.", ""
    fragment = match.group(1)

    formulas = []

    def repl(m):
        latex = html.unescape(next(g for g in m.groups() if g is not None)).strip()
        is_display = m.group(1) is not None or m.group(2) is not None
        try:
            mathml = latex2mathml.converter.convert(
                latex, display="block" if is_display else "inline"
            )
            formulas.append(latex)
            return RLM + mathml + RLM
        except Exception:
            return m.group(0)

    new_fragment = MATH_RE.sub(repl, fragment)
    if not formulas:
        return False, "No math formulas detected.", ""

    # اصلاح «هٔ» در مسیر HTML
    new_fragment = new_fragment.replace("\u0647\u0654", "\u06c0").replace("\u0654", "")

    # متن ساده را قبل از پاک‌کردن کلیپ‌بورد نگه می‌داریم
    plain = None
    if win32clipboard.IsClipboardFormatAvailable(CF_UNICODETEXT):
        plain = win32clipboard.GetClipboardData(CF_UNICODETEXT)

    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardData(html_fmt, generate_windows_html(new_fragment))
    if plain is not None:
        win32clipboard.SetClipboardData(CF_UNICODETEXT, plain)

    preview_text = f"Converted Formulas ({len(formulas)}):\n" + "-" * 35 + "\n"
    preview_text += "\n\n".join(formulas)
    return True, f"Success! {len(formulas)} formulas optimized.", preview_text


def fix_clipboard():
    """Core logic to convert AI LaTeX to MathML for Word"""
    try:
        win32clipboard.OpenClipboard()
    except Exception:
        return False, "Clipboard is locked by another app.", ""

    try:
        html_fmt = win32clipboard.RegisterClipboardFormat("HTML Format")

        if not win32clipboard.IsClipboardFormatAvailable(html_fmt):
            return _convert_plain_text(html_fmt)

        data = win32clipboard.GetClipboardData(html_fmt)
        html_str = data.decode("utf-8", errors="ignore")

        if not re.search(r'data-math(?:-source)?="', html_str):
            # اگر HTML جدول واقعی دارد، ساختارش را خراب نکن
            if "<table" in html_str.lower():
                return _convert_html_dollars(html_fmt, html_str)
            return _convert_plain_text(html_fmt)

        match = re.search(
            r"<!--StartFragment-->(.*?)<!--EndFragment-->",
            html_str,
            re.DOTALL | re.IGNORECASE,
        )
        if match:
            fragment = match.group(1)
        else:
            body_match = re.search(
                r"<body[^>]*>(.*?)</body>", html_str, re.DOTALL | re.IGNORECASE
            )
            if body_match:
                fragment = body_match.group(1)
            else:
                fragment = re.sub(
                    r"^Version:.*?(?=<html|<body|<!--)",
                    "",
                    html_str,
                    flags=re.DOTALL | re.IGNORECASE,
                )

        if not fragment.strip():
            return False, "Could not extract main fragment.", ""

        found_formulas = []

        def replace_math_tag(m):
            latex_formula = html.unescape(m.group(2))
            display = "block" if 'data-math-display="true"' in m.group(0) else "inline"
            found_formulas.append(latex_formula)
            try:
                return latex2mathml.converter.convert(latex_formula, display=display)
            except Exception:
                return m.group(0)

        new_fragment = re.sub(
            r'<([a-zA-Z]+)[^>]*?data-math(?:-source)?="([^"]+)"[^>]*>.*?</\1>',
            replace_math_tag,
            fragment,
            flags=re.DOTALL,
        )

        if new_fragment == fragment:
            return False, "No changes applied (already optimized).", ""

        new_clipboard_data = generate_windows_html(new_fragment)

        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(html_fmt, new_clipboard_data)

        preview_text = (
            f"Converted Formulas ({len(found_formulas)}):\n" + "-" * 35 + "\n"
        )
        preview_text += "\n\n".join(found_formulas)

        return True, f"Success! {len(found_formulas)} formulas optimized.", preview_text

    except Exception as e:
        return False, f"Error: {str(e)}", ""
    finally:
        win32clipboard.CloseClipboard()


class OptimizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI to Word Optimizer")
        self.root.geometry("450x420")
        self.root.resizable(False, False)

        # Professional Styling
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("TCheckbutton", font=("Segoe UI", 10))

        self.last_clipboard_seq = self.get_clipboard_sequence()

        # --- Top Section (Controls) ---
        top_frame = tk.Frame(root, pady=15)
        top_frame.pack(fill=tk.X)

        self.status_label = tk.Label(
            top_frame,
            text="Copy text from AI to start...",
            font=("Segoe UI", 10),
            fg="#666",
        )
        self.status_label.pack(pady=5)

        self.fix_btn = ttk.Button(
            top_frame, text="Manual Optimize", command=lambda: self.run_fix(auto=False)
        )
        self.fix_btn.pack(pady=10)

        self.auto_fix_var = tk.BooleanVar(value=True)
        self.auto_fix_check = ttk.Checkbutton(
            top_frame,
            text="Enable Auto-Fix (Live Monitoring)",
            variable=self.auto_fix_var,
        )
        self.auto_fix_check.pack(pady=5)

        # --- Bottom Section (Preview) ---
        bottom_frame = tk.Frame(root, padx=15, pady=5)
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            bottom_frame, text="LaTeX Formulas Preview:", font=("Segoe UI", 9, "italic")
        ).pack(anchor="w", pady=2)

        self.preview_box = scrolledtext.ScrolledText(
            bottom_frame,
            height=10,
            font=("Consolas", 10),
            bg="#fdfdfd",
            state=tk.DISABLED,
        )
        self.preview_box.pack(fill=tk.BOTH, expand=True, pady=5)

        # Start background check
        self.root.after(1000, self.check_auto_fix)

    def get_clipboard_sequence(self):
        try:
            return win32clipboard.GetClipboardSequenceNumber()
        except Exception:
            return 0

    def update_preview(self, text):
        self.preview_box.config(state=tk.NORMAL)
        self.preview_box.delete("1.0", tk.END)
        self.preview_box.insert(tk.END, text)
        self.preview_box.config(state=tk.DISABLED)

    def run_fix(self, auto=False):
        self.status_label.config(text="Processing...", fg="#0078D7")
        self.root.update()

        success, message, preview_text = fix_clipboard()
        self.last_clipboard_seq = self.get_clipboard_sequence()

        if success:
            self.status_label.config(text=message, fg="#28a745")
            self.update_preview(preview_text)
        else:
            # Subtle feedback for auto-mode to avoid distraction
            display_msg = (
                message
                if not auto or "math formulas" not in message
                else "Copied (No math detected)"
            )
            self.status_label.config(
                text=display_msg,
                fg="#666" if auto else "#dc3545",
            )

            if not auto:
                self.update_preview("No changes applied.")

    def check_auto_fix(self):
        if self.auto_fix_var.get():
            current_seq = self.get_clipboard_sequence()
            if current_seq != self.last_clipboard_seq and current_seq != 0:
                self.last_clipboard_seq = current_seq
                self.run_fix(auto=True)

        self.root.after(1000, self.check_auto_fix)


if __name__ == "__main__":
    app_root = tk.Tk()

    # Center window
    app_root.update_idletasks()
    width, height = 450, 420
    x = (app_root.winfo_screenwidth() // 2) - (width // 2)
    y = (app_root.winfo_screenheight() // 2) - (height // 2)
    app_root.geometry(f"{width}x{height}+{x}+{y}")

    app = OptimizerApp(app_root)
    app_root.mainloop()