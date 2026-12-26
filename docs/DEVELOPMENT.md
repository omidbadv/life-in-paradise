# راهنمای توسعه | Development Guide

## نیازمندی‌ها

- Python 3.11 یا جدیدتر
- Git
- برای اجرای تست‌ها: pytest (از طریق وابستگی اختیاری dev نصب می‌شود)

## دریافت و نصب

```bash
git clone https://github.com/omidbadv/life-in-paradise.git
cd life-in-paradise
python -m venv .venv
```

فعال‌سازی محیط مجازی:

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

Windows Command Prompt:
```bat
.venv\Scripts\activate.bat
```

Linux و macOS:
```bash
source .venv/bin/activate
```

نصب پروژه و ابزار تست:

```bash
python -m pip install -e ".[dev]"
```

## اجرا

```bash
python -m life_in_paradise
```

یا پس از نصب:

```bash
life-in-paradise
```

فرمان‌های فعلی:
- `help`: راهنمای فرمان‌ها
- `status`: زمان فعلی جهان
- `advance 60`: جلو بردن ساعت جهان به اندازهٔ ۶۰ دقیقه
- `quit`: خروج

رابط فعلی یک نمونهٔ متنی اولیه است؛ هنوز موتور گفتار یا صدای فضایی به آن متصل نشده است.

## اجرای تست‌ها

```bash
python -m pytest -q
```

GitHub Actions نیز تست‌ها را هنگام push به main و pull request اجرا می‌کند.

## قرارداد تغییرات

- منطق شبیه‌سازی را از رابط کاربری و موتور صوتی جدا نگه دارید.
- برای هر رفتار جدید تست اضافه کنید.
- از ساعت واقعی سیستم برای زمان داخل بازی استفاده نکنید.
- متن‌های قابل نمایش را به‌تدریج به سامانهٔ localization منتقل کنید.
- قابلیت‌های ضروری باید مسیر غیر بصری و صفحه‌کلیدمحور داشته باشند.
- تغییرات بزرگ را به commitهای کوچک و قابل بازبینی تقسیم کنید.
