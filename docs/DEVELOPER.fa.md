# راهنمای توسعه‌دهنده — django-resume (فارسی)

این سند مرجع فارسی توسعه‌دهندگان برای نگهداری، گسترش و به‌روزرسانی پروژه است.
برای نصب و معرفی امکانات، `README.fa.md` را ببینید. نسخهٔ انگلیسی:
[`DEVELOPER.md`](DEVELOPER.md).

## ۱. نمای کلی معماری

```
مرورگر (فارسی/انگلیسی، RTL/LTR، روشن/تاریک، PWA)
        |  HTTP :8000 (شبکهٔ محلی / سرور)
        v
Gunicorn (۲ worker) -- WhiteNoise (فایل‌های استاتیک فشرده)
        |
Django 5.2 (config/)
  |- resume/     رزومهٔ عمومی، فرم تماس، SEO، middleware زبان، مدل‌ها،
  |              فرمان seed و مسیرهای PWA (sw.js، manifest، offline)
  |- dashboard/  محدودیت ورود، middleware بی‌فعالیتی، CRUD عمومی، داشبورد
  |- SQLite      db.sqlite3 (دادهٔ اجرا، خارج از git)
  |- media/      فایل‌های بارگذاری‌شده (دادهٔ اجرا، خارج از git)
  |- static/     tokens.css، CSS اجزا، JS، فونت‌ها، آیکون‌ها، manifest و sw.js
  |- locale/fa/  کاتالوگ gettext (فایل .po و .mo کامیت‌شده)
  |- geoip/      پایگاه دادهٔ کشور DB-IP همراه پروژه
  `- vendor/wheels/<arch>/  مخزن چرخ‌های نصب آفلاین
```

تنظیمات اصلی در `config/settings.py` است و با `.env` کنترل می‌شود
(`.env.example` را ببینید). هرگز `.env`، `db.sqlite3`، `media/`، `logs/`،
`run/`، `staticfiles/` و `backups/` را در git قرار ندهید.

## ۲. اجرای محلی برای توسعه

```bash
git clone https://github.com/HadiJad/django-resume.git
cd django-resume
bash install.sh --yes
.venv/bin/python manage.py runserver 0.0.0.0:8000
# یا: bash start.sh --dev
```

دستورهای پرکاربرد:

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py makemigrations resume
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py makemessages -l fa
.venv/bin/python manage.py compilemessages -l fa
.venv/bin/python manage.py test
.venv/bin/python manage.py check
```

کاربر مدیر پیش‌فرض که `install.sh` می‌سازد: `admin` / `admin+123456`.
بلافاصله گذرواژه را از `/dashboard/security/` تغییر دهید.

## ۳. اسکریپت‌های چرخهٔ عمر و امنیت داده

| اسکریپت | کاربرد |
|---------|--------|
| `install.sh` | ساخت `.venv`، نصب وابستگی‌ها (PyPI یا چرخ‌های آفلاین)، حفظ/ساخت `.env`، مهاجرت، جمع‌آوری استاتیک، کامپایل ترجمه‌ها، seed، ساخت کاربر `admin`، نصب واحد systemd یا حالت PID و شروع سرویس. |
| `update.sh` | دریافت آخرین شاخهٔ `origin` از GitHub، پشتیبان‌گیری از `db.sqlite3` (با API پشتیبان آنلاین SQLite) و `media/` در `backups/update-<timestamp>/`، به‌روزرسانی امن کد، نصب وابستگی‌ها، تازه‌سازی GeoIP، توقف سرویس، مهاجرت، اجرای seed تکرارپذیر برای توانمندی‌ها و بخش‌های صفحهٔ جدید، استانداردسازی تصاویر بارگذاری‌شدهٔ قبلی، جمع‌آوری استاتیک، کامپایل ترجمه‌ها و راه‌اندازی دوباره. در صورت خطای مهاجرت، پایگاه داده به‌طور خودکار از نسخهٔ پشتیبان بازگردانده و سرویس دوباره اجرا می‌شود. |
| `start.sh` / `stop.sh` / `restart.sh` | مدیریت سرویس با systemd در صورت وجود، وگرنه Gunicorn + فایل PID. |
| `uninstall.sh` | حذف سرویس/cron/venv/پروژه؛ `--backup` پیش از حذف از `db.sqlite3` و `media/` پشتیبان می‌سازد. |

`update.sh` هرگز `.env`، `db.sqlite3` یا `media/` را بازنویسی نمی‌کند. اجرای
معمول: `bash update.sh`. گزینهٔ `--force` فقط برای دور ریختن تغییرات کد
ردیابی‌شده، `--no-backup` برای رد کردن پوشهٔ پشتیبان و `--refresh-wheels`
برای بازسازی چرخ‌های آفلاین روی میزبان متصل به اینترنت است.

## ۴. PWA و رفتار آفلاین

- `static/manifest.webmanifest` اپلیکیشن مستقل موبایل را تعریف می‌کند
  (نام، آیکون‌ها، رنگ‌ها، نشانی شروع `/`).
- `static/js/pwa.js` سرویس‌ورکر `/sw.js` را با دامنهٔ ریشه در بارگذاری صفحه
  ثبت می‌کند.
- `resume/views.py` مسیرهای `/sw.js`، `/manifest.webmanifest` و `/offline/` را
  ارائه می‌دهد.
- `static/sw.js` صفحهٔ آفلاین، CSS، JS، فونت‌ها و آیکون‌ها را پیش‌ذخیره می‌کند.
  ناوبری HTML ابتدا از شبکه و در صورت قطعی از صفحهٔ آفلاین ذخیره‌شده استفاده
  می‌کند؛ فایل‌های `/static/` ابتدا از حافظه و سپس در پس‌زمینه تازه می‌شوند.
  درخواست‌های POST و درخواست‌های خارج از دامنه هرگز ذخیره نمی‌شوند.
- هنگام تغییر فایل‌های استاتیک ذخیره‌شده، مقدار `CACHE_VERSION` در
  `static/sw.js` را افزایش دهید تا مرورگر نسخهٔ جدید را دریافت کند.
- فراداده‌های PWA (`manifest`، `theme-color`، برچسب‌های Apple و mobile capable)
  در `templates/base.html` و `templates/dashboard/base_dashboard.html` قرار
  دارند.

## ۵. تشخیص زبان و GeoIP

`resume/i18n.py` زبان درخواست را به این ترتیب تعیین می‌کند:

1. پارامتر `?lang=fa|en`
2. کوکی `lang`
3. `SiteSettings.default_language` اگر `fa` یا `en` باشد (نه `auto`)
4. کشور از GeoIP: `IR` ← فارسی، بقیهٔ کشورها ← انگلیسی
5. آی‌پی خصوصی/شبکهٔ محلی ← فارسی
6. `DEFAULT_LANGUAGE` در `.env`

جست‌وجوی کشور از اولین فایل `*.mmdb` در `geoip/` (یا `GEOIP_DB`) استفاده
می‌کند. اگر `geoip2`/`maxminddb` نصب نباشد یا فایل نامعتبر باشد، بدون خطا به
قواعد بعدی برمی‌گردد. پشت پراکسی معتبر، `TRUST_PROXY_HEADERS=True` را روشن
کنید تا از `X-Forwarded-For` استفاده شود.

## ۶. تم، رنگ‌ها و فونت‌ها

همهٔ رنگ‌ها، فونت‌ها، شعاع‌ها، سایه‌ها و فاصله‌ها در متغیرهای CSS فایل
`static/css/tokens.css` تعریف شده‌اند. پالت روشن (`html[data-theme="light"]`)
و تیره (`html[data-theme="dark"]`) جداگانه هستند؛ اجزا باید فقط از متغیرها
استفاده کنند و رنگ خام ننویسند.

- فارسی با فونت همراه **Vazirmatn** و انگلیسی با **Inter** نمایش داده می‌شود.
- `static/js/theme.js` صفت `data-theme` را تغییر می‌دهد، در `localStorage`
  ذخیره می‌کند و `<meta name="theme-color">` را به‌روز می‌کند؛ اسکریپت داخل
  `<head>` تم ذخیره‌شده/سیستم را پیش از اولین رسم اعمال می‌کند تا پرش رنگ
  نداشته باشیم.
- رنگ تأکیدی از `SiteSettings.accent_color` به‌صورت متغیر CSS روی `<body>`
  نوشته می‌شود و `SiteSettings.accent_contrast` رنگ متن خوانا را محاسبه
  می‌کند.

هنگام افزودن رابط جدید، هر رنگ جدید را در هر دو پالت روشن و تاریک تعریف کنید
و هر دو زبان و جهت RTL/LTR را آزمایش کنید.

## ۷. گسترش پروژه

### نقشهٔ محتوای قابل مدیریت در داشبورد

همهٔ بخش‌های محتوای عمومی از `/dashboard/` قابل ویرایش هستند:

- مدل‌های تک‌ردیفی: `Profile` (صفحهٔ پروفایل) شامل عکس، هویت، خلاصه و
  اطلاعات تماس دوزبانه، آمادگی به کار، ترجیحات کاری، سال‌های تجربه، ساعات
  تماس و فایل PDF رزومه؛ `SiteSettings` (صفحهٔ تنظیمات سایت) شامل نام سایت،
  توضیح متا و یادداشت پاورقی دوزبانه، تصویر اشتراک، رنگ تأکیدی، زبان
  پیش‌فرض و ایمیل تماس.
- جدول‌های عمومی (`dashboard/registry.py` ← `ModelSpec`): `skills`،
  `capabilities`، `experience`، `achievements`، `projects`، `education`،
  `certifications`، `testimonials`، `social-links` و `messages`. هر جدول
  جست‌وجو، فیلتر، مرتب‌سازی، صفحه‌بندی و عملیات افزودن/ویرایش/حذف را بر اساس
  پرچم‌های `ModelSpec` دارد.
- `PageSection` (`page-sections`) جدولی با کلیدهای ثابت است که در جا ویرایش
  می‌شود: یک ردیف برای هر بخش عمومی (`about`، `capabilities`، `skills`،
  `experience`، `projects`، `education`، `testimonials`، `contact`) همراه با
  نمایش/پنهان‌سازی و برچسب/عنوان/زیرعنوان دوزبانه. `can_create=False` و
  `can_delete=False` مجموعهٔ بخش‌ها را ثابت نگه می‌دارند؛ عنوان خالی به
  پیش‌فرض‌های ترجمه‌شده در `resume/views.py::_default_sections()` برمی‌گردد.
- مهاجرت `0003_seed_page_sections` کلیدهای قدیمی `Profile.show_*` را به
  `PageSection` منتقل می‌کند و `0004_remove_profile_section_toggles` فیلدهای
  قدیمی را حذف می‌کند. `seed_resume` کارت‌های پیش‌فرض `Capability` و ردیف‌های
  جاافتادهٔ `PageSection` را به‌صورت تکرارپذیر می‌سازد؛ `update.sh` آن را پس
  از مهاجرت‌ها اجرا می‌کند تا نصب‌های موجود داده‌های پیش‌فرض جدید را بدون
  بازنویسی ویرایش‌ها دریافت کنند.
- `PageSection.ensure_defaults()` هر کلید جاافتادهٔ بخش را در زمان اجرا اضافه
  می‌کند؛ بنابراین افزودن کلید جدید به `PageSection.Key` برای پایگاه‌های
  دادهٔ موجود نیازی به مهاجرت داده ندارد.
- تصاویر بارگذاری‌شده توسط `ImageResizeMixin` و `resume/images.py`
  (`resize_upload`) استاندارد می‌شوند: چرخش بر اساس EXIF، برش از مرکز با
  `ImageOps.fit`، قرارگیری تصاویر شفاف روی زمینهٔ سفید و ذخیره به‌صورت JPEG
  بهینه با ابعاد دقیق:
  - عکس پروفایل `۵۱۲ × ۵۱۲` (مربع)
  - تصویر توانمندی `۸۰۰ × ۴۵۰` (۱۶:۹)
  - تصویر پروژه `۱۲۰۰ × ۶۷۵` (۱۶:۹)
  - تصویر گواهی‌نامه `۸۰۰ × ۴۵۰` (۱۶:۹)
  - تصویر نمایهٔ توصیه‌نامه `۲۵۶ × ۲۵۶` (مربع)
  - تصویر اشتراک‌گذاری (OG) `۱۲۰۰ × ۶۳۰`
  تصاویر خیلی کوچک بزرگ و تصاویر بزرگ کوچک می‌شوند تا هر بارگذاری‌ای یکسان
  نمایش داده شود. متن راهنمای فرم‌های داشبورد (از `help_text` مدل) اندازهٔ
  خروجی و اندازهٔ پیشنهادی منبع را نشان می‌دهد و قالب‌ها از `width`/`height`
  هماهنگ استفاده می‌کنند.
- `config/urls.py::media_file` مسیر `MEDIA_ROOT` را در همهٔ حالت‌ها (از جمله
  `DEBUG=False`) در `MEDIA_URL` ارائه می‌دهد؛ چون Gunicorn + WhiteNoise فقط
  `staticfiles/` را ارائه می‌کند و فایل‌های بارگذاری‌شده را نه. برای کارایی
  بیشتر می‌توان `/media/` را در پراکسی معکوس مستقیماً ارائه کرد و این مسیر
  را به‌عنوان جایگزین نگه داشت.
- دستور `manage.py normalize_media [--dry-run]` تصاویر قبلی را که پیش از
  استانداردسازی بارگذاری شده‌اند تبدیل می‌کند، فیلد مدل را به‌روز می‌کند و
  فایل قدیمی را حذف می‌کند؛ تکرارپذیر است (JPEGهای استاندارد رد می‌شوند) و
  `update.sh` آن را پس از مهاجرت‌ها اجرا می‌کند. همهٔ خروجی‌ها انگلیسی است.
- کارت‌های `Capability` و تصاویر `Certification` هر دو در صفحهٔ عمومی و
  داشبورد نمایش داده می‌شوند؛ استایل‌های `cert-thumb` و `capability-media`
  فقط از متغیرهای تم استفاده می‌کنند.

### افزودن مدل قابل مدیریت در داشبورد

1. مدل را با فیلدهای دوزبانه و ترتیب در `resume/models.py` اضافه کنید.
2. `makemigrations resume && migrate` را اجرا کنید.
3. یک `ModelForm` در `dashboard/forms.py` بسازید.
4. یک `ModelSpec` در `dashboard/registry.py` ثبت کنید؛ مسیرهای فهرست،
   افزودن، ویرایش و حذف و جدول فیلترشونده خودکار ساخته می‌شوند.
5. پیوندها را در `templates/dashboard/base_dashboard.html` و
   `templates/dashboard/overview.html` اضافه کنید.
6. مدل را در `resume/admin.py` ثبت کنید.
7. نمایش عمومی را در `resume/views.py` و قالب‌های `templates/public/index.html`
   یا `templates/public/cv_print.html` اضافه کنید.
8. متن‌های جدید را در `{% translate %}` / `_()` بپیچید،
   `locale/fa/LC_MESSAGES/django.po` را به‌روز کنید و با `compilemessages`
   کامپایل کنید.
9. برای CRUD، نمایش عمومی و ترجمه‌ها آزمون اضافه کنید.

### تغییر قالب یا اسکریپت موجود

- هیچ منبع خارجی در قالب‌ها و static قرار ندهید (آزمون بازرسی آفلاین وجود
  `http(s)://` را بررسی می‌کند).
- خروجی اسکریپت‌های نصب و به‌روزرسانی فقط انگلیسی باشد.
- پس از تغییر فایل‌های استاتیک، نسخهٔ کش سرویس‌ورکر را افزایش دهید.
- پیش از ارسال تغییرات، کل آزمون‌ها و `manage.py check` را اجرا کنید.

## ۸. آزمون و عیب‌یابی

```bash
.venv/bin/python manage.py test
.venv/bin/python manage.py check
```

مجموعهٔ فعلی: **۶۷ آزمون** (ابزارها، i18n/GeoIP، احراز هویت و CRUD داشبورد،
مدیریت توانمندی‌ها و بخش‌های صفحه، تصاویر گواهی‌نامه‌ها، استانداردسازی دقیق
تصاویر همهٔ فیلدها، تکرارپذیری استانداردسازی تصاویر قبلی، ارائهٔ `/media/` در
حالت تولید، مسیرهای PWA و بازرسی آفلاین دارایی‌ها).

- بازرسی آفلاین قالب‌ها/استاتیک: پوشه‌های `templates/` و `static/` نباید نشانی
  خارجی داشته باشند.
- بررسی دستی مسیرهای PWA:
  `curl -i http://127.0.0.1:8000/sw.js`،
  `curl -i http://127.0.0.1:8000/manifest.webmanifest`،
  `curl -i http://127.0.0.1:8000/offline/`.
- تشخیص زبان را با `?lang=fa|en`، از نشانی شبکهٔ محلی یا با آی‌پی عمومی و
  پایگاه GeoIP همراه بررسی کنید.
- لاگ‌ها: `logs/app.log`، `logs/access.log` و برای systemd دستور
  `journalctl -u django-resume`.
