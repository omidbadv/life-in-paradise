# `national_sectors` — ماژول بخش‌های راهبردی، فناوری و مدنی (`life-in-paradise`)

پکیج کاملاً ماژولار، خالص پایتون (بدون وابستگی خارجی) و دسترس‌پذیر برای صفحه‌خوان (`aria-live` دوزبانه فارسی `fa` و انگلیسی `en`) با پوشش کامل **۵۰۰ استان مستقل (`province_001`..`province_500`) و ۵۰۰ ایالت مجزا (`state_001`..`state_500`) — مجموعاً ۱٬۰۰۰ منطقه اداری**.

## ساختار ماژول‌ها
- `national_sectors/registry.py`: رجیستری سبک و قطعی برای ۱٬۰۰۰ منطقه با دسترسی `O(1)` و پشتیبانی از `nation_registry` خارجی.
- `national_sectors/accessibility.py`: صف اعلانات دوزبانه (`fa`/`en`) با `aria-live` (`polite` / `assertive`) و کلیدهای صوتی `sound_gen/`.
- `national_sectors/defense.py`: ارتش (نیروی زمینی، نیروی هوایی، و نیروی دریایی مستقر در مناطق ساحلی با پوشش فرماندهی دریایی برای مناطق داخلی)، آمادگی، درجات، آموزش و اعزام امداد اضطراری.
- `national_sectors/aerospace.py`: پایگاه‌های پرتاب، مراکز کنترل، ایستگاه‌های زمینی ماهواره، آشیانه‌های پژوهش، کنترل پنجره پرتاب بر اساس وضعیت جوی (`weather_time/`) و مدیریت ماهواره‌ها.
- `national_sectors/ai_hubs.py`: ابررایانه‌ها و مراکز هوش مصنوعی، تقاضای برق و سرمایش (`infrastructure_system/`)، مدل‌های ملی، خدمات هوش مصنوعی و ممیزی ایمنی.
- `national_sectors/knowledge_companies.py`: شرکت‌های دانش‌بنیان و استارتاپ‌های فناوری عمیق، ثبت اختراع، مراحل سرمایه‌گذاری، معافیت مالیاتی (`economy_banking/`) و فرصت‌های شغلی (`education_system/` و `jobs_sim/`).
- `national_sectors/charities_ngos.py`: مؤسسات خیریه و سازمان‌های مردم‌نهاد (NGO) مجزا در هر ۱٬۰۰۰ منطقه، کمک‌های مالی، پویش‌های داوطلبی و پویش‌های بحران.
- `national_sectors/engine.py`: موتور یکپارچه `NationalSectorsManager` با `schema_version = 1`، ذخیره و بارگذاری فشرده Delta JSON، و تیک شبیه‌سازی بین‌بخشی.

## یک دستور واحد ویندوز (`cmd`) برای استخراج و اجرای تست‌ها

```cmd
powershell -NoProfile -Command "Expand-Archive -Path 'life_in_paradise_national_sectors.zip' -DestinationPath '.' -Force" && python -m unittest discover -s tests -p "test_national_sectors.py" -v
```
