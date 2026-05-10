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


def fix_clipboard():
    """Core logic to convert Gemini LaTeX to MathML for Word"""
    try:
        win32clipboard.OpenClipboard()
    except Exception:
        return False, "Clipboard is locked by another app.", ""

    try:
        html_fmt = win32clipboard.RegisterClipboardFormat("HTML Format")

        if not win32clipboard.IsClipboardFormatAvailable(html_fmt):
            return False, "No HTML data found in clipboard.", ""

        data = win32clipboard.GetClipboardData(html_fmt)
        html_str = data.decode("utf-8", errors="ignore")

        if "data-math" not in html_str:
            return False, "No math formulas (data-math) detected.", ""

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
            latex_formula = m.group(2)

            # ---> این خط را اضافه کنید تا مشکل < و > و سایر کاراکترهای HTML حل شود <---
            latex_formula = html.unescape(latex_formula)

            found_formulas.append(latex_formula)
            try:
                return latex2mathml.converter.convert(latex_formula)
            except Exception:
                return m.group(0)

        new_fragment = re.sub(
            r'<([a-zA-Z]+)[^>]*?data-math="([^"]+)"[^>]*>.*?</\1>',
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
        self.root.title("Gemini to Word Optimizer")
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
            text="Copy text from Gemini to start...",
            font=("Segoe UI", 10),
            fg="#666",
        )
        self.status_label.pack(pady=5)

        self.fix_btn = ttk.Button(
            top_frame, text="Manual Optimize", command=lambda: self.run_fix(auto=False)
        )
        self.fix_btn.pack(pady=10)

        self.auto_fix_var = tk.BooleanVar()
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
                fg="#dc3545" if not auto and success is False else "#666",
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
