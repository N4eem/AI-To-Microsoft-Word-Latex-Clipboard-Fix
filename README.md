# Universal AI-to-Word Equation Optimizer 🧮
*(متن فارسی در ادامه آورده شده است / Persian version below)*

A lightweight Python tool designed to bridge the gap between AI-generated LaTeX and Microsoft Word. This utility monitors your clipboard and automatically converts LaTeX formulas from **all major AI assistants** into MathML, allowing for seamless pasting as native, editable Word equations.

## ✨ Features
- **Multi-AI Support:** Works with **Gemini, ChatGPT, Claude, DeepSeek, Grok**, and more.
- **Auto-Fix (Live Monitoring):** Automatically detects and converts LaTeX when you copy text.
- **HTML Entity Decoding:** Fixes broken characters like `<` and `>` often found in AI web exports.
- **Native Word Support:** Pastes as professional Office Math objects (fully editable), not images.
- **Preview Panel:** See exactly which formulas were processed in real-time.

## 🚀 Getting Started

### Prerequisites
- Windows OS (Required for `win32clipboard`)
- Python 3.10+

### Installation
1. Clone the repository:
   ```bash
   git clone [https://github.com/n4eem/gemini-to-word-optimizer.git](https://github.com/n4eem/gemini-to-word-optimizer.git)
   cd gemini-to-word-optimizer
Install required dependencies:

Bash
pip install latex2mathml pywin32


## 🛠 Usage
1. Run the script: `python main.py`
2. **Enable Auto-Fix:** Check the "Enable Auto-Fix" box for background monitoring.
3. **Copy:** Copy any text containing math from your favorite AI (Gemini, ChatGPT, Claude, etc.).
4. **Paste:** Paste (`Ctrl + V`) directly into Microsoft Word.

## 📝 License
This project is open-source and available under the MIT License.

---


# بهینه‌ساز فرمول‌های هوش مصنوعی برای Word 🧮

یک ابزار کاربردی پایتون برای تبدیل کدهای LaTeX تولید شده توسط مدل‌های مختلف هوش مصنوعی به فرمت قابل درک برای Microsoft Word. این برنامه کلیپ‌بورد شما را مانیتور کرده و فرمول‌های کپی شده را به MathML تبدیل می‌کند تا به صورت معادلات استاندارد و قابل ویرایش در ورد پیست شوند.

## ✨ ویژگی‌ها
- **پشتیبانی جامع:** سازگار با تمام هوش مصنوعی‌ها از جمله **Gemini, ChatGPT, Claude, DeepSeek, Grok** و غیره.
- **اصلاح خودکار (Live Monitoring):** تبدیل آنی فرمول‌ها بلافاصله پس از کپی کردن متن بدون نیاز به دخالت دستی.
- **رفع خطای کاراکترها:** اصلاح خودکار مشکل نمایش `<` و `>` که در خروجی وب هوش مصنوعی‌ها رایج است.
- **خروجی Native Word:** فرمول‌ها به صورت معادلات بومی آفیس پیست می‌شوند (نه عکس یا متن ساده).
- **پنل پیش‌نمایش:** نمایش لحظه‌ای فرمول‌های شناسایی شده.

## 🚀 شروع به کار

### پیش‌نیازها
- سیستم عامل ویندوز
- پایتون 3.10 به بالا

### نصب
۱. کلون کردن مخزن:
   ```bash
   git clone [https://github.com/n4eem/gemini-to-word-optimizer.git](https://github.com/n4eem/gemini-to-word-optimizer.git)
   cd gemini-to-word-optimizer
۲. نصب کتابخانه‌های مورد نیاز:

Bash
pip install latex2mathml pywin32

🛠 راهنمای استفاده
۱. اجرای برنامه: python main.py
۲. فعال‌سازی حالت خودکار: تیک گزینه "Enable Auto-Fix" را بزنید.
۳. کپی: متن یا فرمول را از چت‌بات مورد نظر (ChatGPT, Claude, etc) کپی کنید.
۴. پیست: در محیط Word کلیدهای Ctrl + V را بزنید تا فرمول به صورت خودکار و صحیح درج شود.