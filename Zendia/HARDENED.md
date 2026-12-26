# Zendia — نسخه سخت‌شده محمد (Hardened fork)

این فورک از [Planckify-Labs/zendia-desktop](https://github.com/Planckify-Labs/zendia-desktop)
گرفته شده و برای استفاده شخصی محمد تغییر کرده است. تغییرات با اسکریپت
`patches/apply_hardening.py` اعمال می‌شوند و در بیلد GitHub Actions قبل از
کامپایل اجرا می‌شود؛ یعنی فایل نصبی دقیقاً از همین کد عمومی ساخته می‌شود.

## چه چیزی حذف/درست شد

- **هوش مصنوعی کاملاً غیرفعال:** ایجنت‌ها (AgentServer) هیچ‌وقت اجرا نمی‌شوند
  (تنها نقطه شروعشان مسدود شده)، باینری‌اش از ورک‌اسپیس و بسته‌بندی حذف شده،
  دکمه‌ها و پنل‌های AI از تولبار، منوهای راست‌کلیک (Ask / Mention)، پالت
  دستورها و تنظیمات برداشته شده‌اند. هیچ سوکت شنونده‌ای باز نمی‌شود.
  کد مرده AI داخل باینری می‌ماند (حذف کاملش بازنویسی چند هفته‌ای است) ولی
  هیچ مسیر اجرایی به آن نمی‌رسد.
- **آپدیت:** نصب خودکار پیش‌فرض خاموش است، چک دوره‌ای ۱۲ ساعته حذف شده
  (فقط چک دستی از About)، امکان تغییر مسیر آپدیت با متغیر محیطی
  `ZENDIA_UPDATE_FEED_URL` برداشته شده و فید آپدیت به ریلیزهای همین فورک
  (`MadaraSoS/zendia-desktop`) اشاره می‌کند.
- **پیشنهاد جستجو** به‌صورت پیش‌فرض خاموش است؛ تایپ شما در نوار آدرس به
  موتور جستجو فرستاده نمی‌شود مگر خودتان روشنش کنید.
- تورنت و افزونه‌ها دست نخورده‌اند. uBlock Origin مثل قبل پیش‌فرض نصب
  می‌شود. ابزارهای دانلود ویدیو (yt-dlp/ffmpeg/deno) و Widevine فقط وقتی
  دانلود می‌شوند که خودتان از آن قابلیت استفاده کنید.

## چه چیزی هنوز ریسک دارد (صادقانه)

- موتور Ladybird هنوز **آلفا**ست؛ برای بانک و حساب‌های مهم استفاده نکنید.
- سندباکس روی ویندوز ضعیف‌تر از کروم/فایرفاکس است.
- فایل نصبی **امضای دیجیتال ندارد**؛ هشدار SmartScreen طبیعی است. SHA-256
  کنار فایل را با فایل دانلودشده مقایسه کنید.
- آپدیت هنوز فقط با SHA-256 از همان ریلیز بررسی می‌شود، امضای جداگانه
  ندارد؛ برای همین نصب خودکار خاموش است و آپدیت دستی است.
- بیلد ویندوز در GitHub Actions ممکن است چند دور اصلاح لازم داشته باشد؛
  تا وقتی ران سبز نشده، ادعای «کار می‌کند» نداریم.

---

# Zendia — Mohammad's hardened fork (English summary)

Fork of Planckify-Labs/zendia-desktop with AI agents hard-disabled
(spawn chokepoint blocked, binary removed from workspace/packaging, all AI
UI contributions stripped), updater made manual-only with auto-install off
by default and the `ZENDIA_UPDATE_FEED_URL` override removed, feed pointed
at this fork's releases, and search suggestions off by default. Torrent and
extensions unchanged. Changes are applied by `patches/apply_hardening.py`
at CI build time so the installer is built transparently from this source.
Remaining risks: alpha Ladybird engine, weaker Windows sandbox, unsigned
installer, SHA-256-only update verification (hence manual updates).
