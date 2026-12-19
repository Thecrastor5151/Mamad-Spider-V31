# راهنمای راه‌اندازی Mamad Spider V3.1 Turbo روی Render

## قبل از شروع

- این بسته سورس و دستور ساخت Docker image است، نه ایمیج از پیش منتشرشده. برای Render بدون اتصال حساب GitHub از گزینه Existing Image استفاده می‌کنیم.
- کلیدهای API و توکن را فقط در Render > Environment وارد کن. فایل `.env`، دیتابیس واقعی، فایل بکاپ، اسکرین‌شات کلیدها و ZIP قدیمی را در مخزن جدید قرار نده. اگر توکن یا کلید در گذشته افشا شده، ابتدا آن را لغو/تعویض کن.
- یک مخزن خصوصی تازه برای سورس تمیز بساز تا لازم نباشد تاریخچه مخزن قبلی را عمومی کنی. عمومی کردن ایمیج به معنی قابل دسترسی بودن کد داخل آن است؛ اگر نمی‌خواهی کد عمومی شود، گزینه ایمیج خصوصی را انتخاب کن.

## مرحله ۱ — ساخت ایمیج در GitHub (بدون اتصال به Render)

1. ZIP را استخراج کن. در https://github.com/new مخزن Private به نام `Mamad-Spider-V31` بساز.
2. محتویات استخراج‌شده را در ریشه مخزن آپلود کن، نه خود ZIP. فایل‌های پایتون، `requirements.txt`، `Dockerfile`، `.dockerignore` و `.gitignore` باید در ریشه باشند. دو فایل تست باید داخل پوشه `tests/` باشند. فایل `.env.example` فقط الگوست و می‌تواند در مخزن باشد.
3. فایل `.github/workflows/publish.yml` را در همین مسیر آپلود کن. اگر فایل منیجر گوشی پوشه‌های مخفی را نشان نمی‌دهد، نمایش Hidden files را فعال کن. در GitHub نیز می‌توانی Add file > Create new file را بزنی، نام کامل `.github/workflows/publish.yml` را وارد کنی و محتوای فایل workflow را پیست کنی. برای فایل‌های تست هم همین روش با `tests/test_core.py` و `tests/test_turbo.py` قابل استفاده است.
4. Commit changes را بزن. مطمئن شو همه فایل‌ها در شاخه اصلی مخزن (معمولاً main) قرار دارند.
5. در مخزن به تب Actions برو. اگر Actions غیرفعال است، از Settings > Actions > General اجازه اجرای workflow را فعال کن. Workflow با نام `Publish Mamad Spider Docker image` را انتخاب کن، Run workflow را بزن و شاخه main را انتخاب کن.
6. منتظر تیک سبز بمان. این workflow ایمیج linux/amd64 را می‌سازد، ۱۸ تست را داخل ایمیج اجرا می‌کند و سپس با GITHUB_TOKEN داخلی GitHub به GHCR منتشر می‌کند. برای این مرحله توکن Telegram یا Groq لازم نیست. در Summary اجرای موفق، آدرس ایمیج را کپی کن:

```
ghcr.io/USERNAME/mamad-spider-v31:latest
```

به جای USERNAME نام کاربری GitHub (حروف کوچک) خودت قرار می‌گیرد. تا زمانی که workflow موفق نشده، این آدرس قابل استفاده نیست. اگر GitHub Actions محدودیت حساب یا سهمیه داشت، باید همان محدودیت را حل کنی یا از روش ساخت Docker روی کامپیوتر استفاده کنی.

## مرحله ۲ — تعیین دسترسی ایمیج

مسیر ساده: در پروفایل GitHub بخش Packages، بسته `mamad-spider-v31` را باز کن. در Package settings > Change visibility، گزینه Public را انتخاب کن و تأیید کن. این کار فقط ایمیج را عمومی می‌کند؛ مخزن خصوصی می‌ماند. چون ایمیج شامل سورس است، فقط اگر با عمومی بودن کد موافقی این کار را انجام بده.

مسیر خصوصی: بسته را Private نگه دار. در GitHub یک Personal access token (classic) با حداقل مجوز `read:packages` بساز که به بسته دسترسی دارد. در Render هنگام Existing Image، Credential > Add credential را بزن، رجیستری GitHub Container Registry را انتخاب کن و نام کاربری و PAT را وارد کن. PAT را داخل کد یا فایل ZIP نگذار. این مسیر هم به اتصال Git provider نیاز ندارد، اما احراز هویت رجیستری لازم دارد.

## مرحله ۳ — ساخت سرویس Render

1. https://dashboard.render.com/ را باز کن.
2. New + > Web Service را بزن.
3. در Source Code گزینه Existing Image (Docker) را انتخاب کن، نه Git Provider.
4. Image URL را از Summary مرحله قبل وارد کن. اگر بسته عمومی است credential لازم نیست. اگر خصوصی است credential مرحله ۲ را انتخاب کن. Connect را بزن.
5. تنظیمات زیر را وارد کن:

| کادر | مقدار |
| --- | --- |
| Name | mamad-spider-v31 (یا نام آزاد دیگر) |
| Region | Frankfurt یا منطقه دلخواه |
| Instance Type | Free برای تست |
| Health Check Path | /health |
| Docker Command | خالی / پیش‌فرض Dockerfile |

پورت به‌صورت خودکار از PORT خوانده می‌شود؛ اگر تنظیم دستی لازم شد 10000. Build Command و Start Command برای Existing Image لازم نیستند.

6. در Environment Variables این موارد را اضافه کن:

| Key | Value |
| --- | --- |
| BOT_TOKEN | توکن جدید/معتبر BotFather |
| GROQ_API_KEY | کلید Groq خودت |
| AI_PROVIDER | groq |
| GROQ_MODEL | openai/gpt-oss-20b |
| WEBHOOK_SECRET | یک رشته تصادفی محرمانه حداقل ۳۲ کاراکتر از حروف انگلیسی، اعداد، _ و - |
| WORKERS | 3 |

برای ساخت WEBHOOK_SECRET در Termux می‌توانی از `python -c 'import secrets; print(secrets.token_urlsafe(32))'` استفاده کنی. این مقدار را خصوصی نگه دار. `PUBLIC_URL` معمولاً لازم نیست، چون Render متغیر `RENDER_EXTERNAL_URL` را تنظیم می‌کند. اگر این متغیر در دسترس نبود، URL واقعی HTTPS سرویس را در `PUBLIC_URL` قرار بده و redeploy کن.

متغیرهای اختیاری:

- `GEMINI_API_KEY` و `GEMINI_MODEL`: فقط برای تحلیل تصویر/صوت/ویدیو، PDF چندرسانه‌ای، جستجوی وب و حالت Gemini. مدل باید واقعاً در حساب قابل استفاده باشد؛ خطای 429/503 ممکن است همچنان رخ دهد. چت Groq به این کلید نیاز ندارد.
- `ADMIN_IDS`: شناسه عددی خودت؛ بعد از راه‌اندازی با `/id` به دست می‌آید. چند شناسه با کاما جدا شوند.
- `DATABASE_URL`: آدرس PostgreSQL پایدار؛ برای تست می‌توانی خالی بگذاری تا SQLite استفاده شود. در Render رایگان SQLite با خواب/ری‌استارت پاک می‌شود. PostgreSQL رایگان Render بعد از ۳۰ روز منقضی می‌شود؛ برای حافظه بلندمدت DB مناسب تهیه کن.
- `IMAGE_MODEL` و `REMOVE_BG_API_KEY`: فقط برای ابزارهای تولید تصویر و حذف پس‌زمینه.

7. ربات Termux را با Ctrl+C متوقف کن. اگر در tmux اجرا می‌شود، همان نشست را متوقف کن. Deploy Web Service را بزن. صبر کن تا Live شود. در Logs باید `Telegram identity verified` و `Dispatcher ready` دیده شوند.
8. آدرس `https://نام-سرویس.onrender.com/health` (آدرس واقعی سرویس خودت) را باز کن. سپس در تلگرام `/start`، هوش مصنوعی، انتخاب مدل، Groq سریع و چت هوشمند را انتخاب کن. پیام «سلام» بفرست. برای گروه، مدیر گروه `/souri_on` را بزند؛ Privacy Mode در BotFather و مجوزهای گروه باید مناسب باشند. اعضا را از پردازش پیام‌ها آگاه کن.

## به‌روزرسانی بعدی

پس از اصلاح فایل‌ها، workflow را دوباره Run کن. بعد از موفقیت در Render گزینه Manual Deploy > Deploy latest reference را بزن. اتصال Git provider لازم نیست؛ انتشار ایمیج به‌تنهایی Render را خودکار به‌روز نمی‌کند. همزمان فقط یک نمونه فعال باشد؛ از استقرار همزمان روی دو سرویس با یک توکن اجتناب کن.

## محدودیت رایگان و خطاها

- Render رایگان پس از ۱۵ دقیقه نبود ترافیک ورودی می‌خوابد. درخواست webhook تلگرام می‌تواند بیدارش کند، ولی اولین پاسخ ممکن است حدود یک دقیقه یا بیشتر طول بکشد و ارسال مجدد تلگرام لازم شود. اجرای ۲۴ ساعته بدون وقفه تضمین نمی‌شود. پلن پولی برای همیشه‌روشن بودن لازم است. حافظه محلی رایگان با خواب و ری‌استارت از بین می‌رود.
- اگر Image pull failed دیدی، آدرس ایمیج، موفقیت Actions، visibility یا credential رجیستری را بررسی کن.
- اگر BOT_TOKEN missing یا WEBHOOK_SECRET required دیدی، Environment را اصلاح کن. اگر getMe: HTTP 401 آمد، توکن معتبر نیست.
- اگر /start جواب نداد، ابتدا /health و Logs را بررسی کن؛ نسخه Termux را متوقف نگه دار. خطای 409 می‌تواند ناشی از اجرای همزمان polling باشد.
- اگر Groq 404 دیدی، مقدار GROQ_MODEL را بررسی کن. اگر 429 بود، سهمیه سرویس تمام شده یا محدود شده است. اگر خطای اتصال بود، شبکه/سرویس را بررسی کن. با تغییر مکرر مدل یا نصب دوباره کتابخانه‌ها مشکل سهمیه حل نمی‌شود.
- اگر پاسخ طولانی ناقص بود، `GROQ_MAX_TOKENS` را بیشتر کن (با توجه به سهمیه و سرعت). برای تحلیل عمیق `GROQ_DEEP_TOKENS` قابل تنظیم است.
- پردازش رسانه‌های سنگین روی منابع رایگان محدود است. سقف ورودی پیش‌فرض ۱۵ مگابایت است. ابزارهای وابسته به Gemini یا سرویس‌های دیگر به کلید و سهمیه معتبر خودشان نیاز دارند.

## منابع رسمی

- https://render.com/docs/deploying-an-image
- https://render.com/docs/free
- https://render.com/docs/web-services
- https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry

روش Public Git Repository هم در Render وجود دارد، اما مستندات رسمی آن را برای مخزن عمومی‌ای که متعلق به خودت نیست معرفی می‌کنند؛ به همین دلیل مسیر Existing Image را برای این پروژه انتخاب کرده‌ایم.
