from telegram import keyboard
B='primary'; G='success'; R='danger'; N=None
BACK=[('🏠 منوی اصلی','menu:home',B)]
MENUS={
'home':[
 [('🧠 هوش مصنوعی','menu:ai',B),('🎨 استودیو تصویر','menu:image',B)],
 [('🎬 ابزار ویدیو','menu:video',G),('🎙 استودیو صوت','menu:audio',G)],
 [('📂 ابزار فایل','menu:file',G),('🌐 جستجوی وب','mode:web',B)],
 [('💻 برنامه‌نویسی','mode:coding',B),('📚 دستیار آموزشی','mode:learning',B)],
 [('👥 مدیریت گروه','menu:group',B),('🎮 سرگرمی','menu:fun',G)],
 [('👤 حساب کاربری','account',N),('⚙️ تنظیمات','menu:settings',N)],
 [('❓ راهنما','help',N),('🗑 پاک کردن حافظه','clear:ask',R)]],
'ai':[[('💬 چت هوشمند','mode:chat',B),('🧠 تحلیل عمیق','mode:deep',B)],[('🌐 مترجم','mode:translate',G),('📝 خلاصه‌ساز','mode:summary',G)],[('🗂 مکالمه‌ها','menu:threads',N),('🤖 انتخاب مدل','menu:models',B)],BACK],
'image':[[('🔎 تحلیل عکس','mode:image',B),('🔤 استخراج متن','mode:ocr',G)],[('🎨 تولید تصویر','mode:generate',B),('✂️ حذف پس‌زمینه','mode:removebg',G)],[('🖼 تبدیل PNG','mode:png',G),('📷 تبدیل JPG','mode:jpg',G)],[('😄 ساخت استیکر','mode:sticker',G)],BACK],
'video':[[('📉 فشرده‌سازی','mode:compress',G),('🎵 استخراج MP3','mode:mp3',G)],[('🔍 تحلیل ویدیو','mode:video',B)],BACK],
'audio':[[('🎙 رونویسی ویس','mode:audio',B),('🔊 متن به صوت','mode:tts',G)],[('🎵 تبدیل به MP3','mode:mp3',G)],BACK],
'file':[[('📑 تحلیل PDF و فایل','mode:file',B),('📝 استخراج متن','mode:extract',G)],[('📕 ساخت PDF','mode:pdf',G),('📘 ساخت Word','mode:docx',G)],BACK],
'group':[[('🟢 روشن کردن ممد گپ','group:on',G),('🔴 خاموش کردن','group:off',R)],[('📊 وضعیت گروه','group:status',N),('📝 خلاصه گروه','group:summary',B)],[('🛡 ضد تبلیغ روشن','group:spam_on',G),('ضد تبلیغ خاموش','group:spam_off',R)],[('👋 خوشامد روشن','group:welcome_on',G),('خوشامد خاموش','group:welcome_off',R)],BACK],
'fun':[[('🧩 چیستان','game:riddle',B),('🏆 مسابقه','game:quiz',G)],[('🎲 جرئت یا حقیقت','game:truth',G),('📖 داستان تعاملی','mode:story',B)],[('🏅 امتیاز من','game:score',N)],BACK],
'settings':[[('🎭 شخصیت','menu:personality',B),('🤖 مدل','menu:models',B)],[('🗂 مکالمه‌ها','menu:threads',N),('🗑 پاک کردن حافظه','clear:ask',R)],BACK],
'personality':[[('😄 دوستانه','persona:friendly',B),('🎓 معلم','persona:teacher',B)],[('💻 برنامه‌نویس','persona:coder',B),('🧑‍💼 رسمی','persona:formal',N)],[('🧠 تحلیل‌گر','persona:analyst',B),('✏️ دلخواه','mode:personality',G)],BACK],
'models':[[('⚡ خودکار (اول Groq)','provider:auto',G)],[('Gemini','provider:gemini',B),('🚀 Groq سریع','provider:groq',G)],BACK],
'admin':[[('📊 آمار','admin:stats',B),('📣 پیام همگانی','admin:broadcast',G)],[('⛔ مسدودسازی','admin:block',R),('🔓 رفع مسدودی','admin:unblock',G)],[('👑 اعطای VIP','admin:vip',G),('حذف VIP','admin:unvip',R)],[('💾 پشتیبان','admin:backup',N)],BACK],
}

def menu(name, is_admin=False):
    rows=[list(r) for r in MENUS[name]]
    if name=='home' and is_admin: rows.append([('👑 پنل مدیریت','menu:admin',R)])
    return keyboard(rows)
