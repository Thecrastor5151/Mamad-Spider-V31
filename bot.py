import json, logging, random, re, secrets, time, tempfile, threading, os
from pathlib import Path
from datetime import datetime, timezone
import config as c
import telegram as tg
import ai_engine as ai
import media_tools as media
from menus import menu
from database import Store

log=logging.getLogger('mamad')
PERSONAS={'friendly':'دوستانه و باهوش','teacher':'معلم صبور','coder':'برنامه‌نویس متخصص','formal':'رسمی و حرفه‌ای','analyst':'تحلیل‌گر دقیق'}
MODES={'chat':'چت هوشمند','deep':'تحلیل عمیق','translate':'ترجمه','summary':'خلاصه‌سازی','coding':'برنامه‌نویسی','learning':'آموزش','image':'تحلیل عکس','ocr':'استخراج متن عکس','generate':'تولید تصویر','removebg':'حذف پس‌زمینه','png':'تبدیل به PNG','jpg':'تبدیل به JPG','sticker':'ساخت استیکر','compress':'فشرده‌سازی ویدیو','mp3':'تبدیل به MP3','video':'تحلیل ویدیو','audio':'رونویسی صوت','tts':'متن به صوت فارسی','file':'تحلیل فایل','extract':'استخراج متن فایل','pdf':'ساخت PDF','docx':'ساخت Word','web':'جستجوی وب','story':'داستان تعاملی','personality':'شخصیت دلخواه'}
MEDIA_MODES={'image','ocr','removebg','png','jpg','sticker','compress','mp3','video','audio','file','extract'}
LEGACY={'🧠 چت هوشمند':'chat','💻 برنامه‌نویسی':'coding','🌐 مترجم':'translate','📝 خلاصه‌ساز':'summary','🖼 تحلیل تصویر':'image','🎙 ابزار صوتی':'audio','📚 آموزش':'learning'}
QUESTIONS=[('کدام سیاره به خورشید نزدیک‌تر است؟',['عطارد','زهره','زمین'],0),('پایتخت ژاپن چیست؟',['کیوتو','توکیو','سئول'],1),('عدد اول کدام است؟',['۲۱','۲۷','۲۹'],2),('چه چیزی دندان دارد ولی غذا نمی‌خورد؟',['شانه','ساعت','کفش'],0)]

class Bot:
    def __init__(self,store):
        self.db=store
        self.username=''; self.bot_id=0
    def state(self,chat):
        return self.db.get('chat:'+str(chat),{'mode':'chat','personality':PERSONAS['friendly'],'provider':c.DEFAULT_PROVIDER,'thread':'main','threads':{'main':{'name':'اصلی','history':[]}},'score':0})
    def save(self,chat,s): self.db.put('chat:'+str(chat),s)
    def home(self,chat,uid): tg.send(chat,'🕷️ به Mamad Spider V3.1 Turbo خوش اومدی!\n\nابزار مورد نظرت رو انتخاب کن.',menu('home',uid in c.ADMIN_IDS))
    def back(self): return tg.keyboard([[('🏠 منوی اصلی','menu:home','primary')]])
    def quota(self,uid):
        if uid in c.ADMIN_IDS: return True
        today=datetime.now(timezone.utc).date().isoformat()
        with self.db.lock:
            profile=self.db.get('profile:'+str(uid),{})
            usage=self.db.get('usage:'+str(uid),{})
            n=usage.get('count',0) if usage.get('day')==today else 0
            if n>=c.DAILY_LIMIT*(4 if profile.get('vip') else 1): return False
            self.db.put('usage:'+str(uid),{'day':today,'count':n+1})
        return True
    def ask(self,chat,uid,s,prompt,mode=None,attachment=None,reply=None,history=True):
        if not self.quota(uid): return tg.send(chat,'سهمیه روزانه تمام شد.')
        tg.typing(chat)
        thread=s['threads'][s['thread']]
        old=thread['history'][-2*c.MAX_HISTORY:] if history else []
        try: answer,provider=ai.ask(prompt,old,s['personality'],mode or s['mode'],s['provider'],attachment)
        except ai.AIError as e: return tg.send(chat,'⚠️ '+str(e),self.back(),reply)
        if history:
            # Keep bounded text memory, never store uploaded media bytes.
            thread['history']=(old+[{'role':'user','text':prompt[:8000]},{'role':'assistant','text':answer[:12000]}])[-2*c.MAX_HISTORY:]
            self.save(chat,s)
        tg.send(chat,answer,reply=reply)
    def mode(self,chat,s,mode):
        if mode not in MODES: return tg.send(chat,'حالت ناشناخته است.')
        s['mode']=mode; self.save(chat,s)
        msg='فایل مناسب را بفرست؛ می‌تونی همراهش توضیح هم بنویسی.' if mode in MEDIA_MODES else 'متن یا درخواستت رو بفرست.'
        if mode=='personality': msg='شخصیت مورد نظرت را در یک پیام کوتاه بنویس.'
        tg.send(chat,'✅ '+MODES[mode]+' فعال شد.\n'+msg,self.back())
    def threads(self,chat,s):
        rows=[[('➕ مکالمه جدید','thread:new','success')]]
        for k,t in s['threads'].items(): rows.append([(('✓ ' if k==s['thread'] else '')+t['name'][:35],'thread:'+k,'primary' if k==s['thread'] else None)])
        rows.append([('🗑 حذف مکالمه فعلی','thread:delete','danger')]); rows.append([('🏠 منوی اصلی','menu:home','primary')]); tg.send(chat,'مکالمه‌های مستقل:',tg.keyboard(rows))
    def group(self,chat,uid,s,action,is_group):
        if not is_group: return tg.send(chat,'این بخش را داخل گروه استفاده کن. برای دریافت همه پیام‌ها، تنظیم Privacy Mode در BotFather و دسترسی گروه را بررسی کن.')
        if action=='status': return tg.send(chat,f"ممد گپ: {'روشن' if s.get('souri_enabled') else 'خاموش'}\nضد تبلیغ: {'روشن' if s.get('spam') else 'خاموش'}\nخوشامد: {'روشن' if s.get('welcome') else 'خاموش'}\nپیام‌های ثبت‌شده در حالت گپ: {len(s.get('group_log',[]))}")
        if not tg.admin(chat,uid): return tg.send(chat,'فقط مدیر گروه اجازه دارد.')
        if action=='summary':
            if not s.get('souri_enabled') or not s.get('group_log'): return tg.send(chat,'هنوز پیام قابل خلاصه‌سازی ثبت نشده است.')
            return self.ask(chat,uid,s,'این پیام‌های اخیر گروه را خلاصه کن:\n'+'\n'.join(s['group_log']),mode='summary',history=False)
        if action in ('on','off'):
            s['souri_enabled']=action=='on'
            if action=='off': s['group_log']=[]; s['threads']={'main':{'name':'اصلی','history':[]}}; s['thread']='main'
            msg='🟢 ممد گپ روشن شد. حداکثر ۳۰ پیام اخیر برای خلاصه گروه ذخیره می‌شود و در صورت درخواست خلاصه به سرویس AI ارسال می‌شود. با /souri_off خاموش و پاک می‌شود.' if action=='on' else '🔴 ممد گپ خاموش شد و حافظه گروه پاک شد.'
        elif action in ('spam_on','spam_off','welcome_on','welcome_off'):
            key=action.split('_')[0]; s[key]=action.endswith('_on'); msg='تنظیم گروه ذخیره شد. برای حذف لینک، ربات باید مجوز حذف پیام داشته باشد.'
        else: return
        self.save(chat,s); tg.send(chat,msg)
    def admin(self,chat,uid,s,action):
        if uid not in c.ADMIN_IDS or chat!=uid: return tg.send(chat,'دسترسی مدیریت نداری.')
        if action=='stats':
            users=self.db.users(); state=self.db.all_state(); count=sum(v.get('count',0) for k,v in state.items() if k.startswith('usage:') and v.get('day')==datetime.now(timezone.utc).date().isoformat())
            return tg.send(chat,f'کاربران خصوصی: {len(users)}\nدرخواست‌های ثبت‌شده امروز: {count}\nVIP: {sum(bool(v.get("vip")) for k,v in state.items() if k.startswith("profile:"))}',menu('admin'))
        if action=='backup':
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'mamad-backup.json'; p.write_text(json.dumps(self.db.all_state(),ensure_ascii=False,indent=2),encoding='utf-8'); tg.upload(chat,p)
            return
        if action in ('broadcast','block','unblock','vip','unvip'):
            s['pending_admin']=action; self.save(chat,s)
            tg.send(chat,'متن پیام همگانی را بفرست.' if action=='broadcast' else 'شناسه عددی کاربر را بفرست.',tg.keyboard([[('لغو','admin:cancel','danger')]])); return
        if action=='cancel': s.pop('pending_admin',None); s.pop('broadcast_text',None); self.save(chat,s); return tg.send(chat,'لغو شد.',menu('admin'))
        if action=='confirm' and s.get('broadcast_text'):
            text=s.pop('broadcast_text'); self.save(chat,s); ok=0
            for user,_,_ in self.db.users():
                if self.db.get('profile:'+str(user),{}).get('blocked'): continue
                try: tg.send(user,text); ok+=1
                except tg.TelegramError: pass
                time.sleep(.05)
            return tg.send(chat,f'ارسال موفق: {ok}',menu('admin'))
    def callback(self,query):
        m=query.get('message') or {}; chat=m.get('chat',{}).get('id'); uid=query['from']['id']; action=query.get('data','')
        try: tg.call('answerCallbackQuery',{'callback_query_id':query['id']},timeout=(3,5))
        except tg.TelegramError: pass
        if not chat or self.db.get('profile:'+str(uid),{}).get('blocked'): return
        group=m['chat']['type'] in ('group','supergroup'); s=self.state(chat)
        if group and not action.startswith(('group:','game:')) and action not in ('menu:home','menu:group','menu:fun','help') and not tg.admin(chat,uid): return tg.send(chat,'این تنظیم فقط برای مدیر گروه است.')
        if action.startswith('menu:'):
            name=action.split(':',1)[1]
            if name=='admin' and (uid not in c.ADMIN_IDS or group): return
            if name=='threads': return self.threads(chat,s)
            if name=='home': s['mode']='chat'; self.save(chat,s); return self.home(chat,uid)
            if name in __import__('menus').MENUS: return tg.send(chat,'ابزار مورد نظرت رو انتخاب کن:',menu(name,uid in c.ADMIN_IDS and not group))
        if action.startswith('mode:'): return self.mode(chat,s,action[5:])
        if action.startswith('provider:') and action[9:] in ('auto','gemini','groq'):
            s['provider']=action[9:]; self.save(chat,s); return tg.send(chat,'مدل ذخیره شد. در حالت خودکار، Groq اولویت دارد و Gemini پشتیبان است؛ در حالت Groq یا Gemini فقط همان سرویس برای متن استفاده می‌شود.',menu('models'))
        if action.startswith('persona:') and action[8:] in PERSONAS:
            s['personality']=PERSONAS[action[8:]]; self.save(chat,s); return tg.send(chat,'شخصیت تنظیم شد.',menu('personality'))
        if action=='clear:ask': return tg.send(chat,'حافظه مکالمه فعلی پاک شود؟',tg.keyboard([[('بله، پاک کن','clear:yes','danger'),('لغو','menu:home','primary')]]))
        if action=='clear:yes': s['threads'][s['thread']]['history']=[]; self.save(chat,s); return tg.send(chat,'حافظه مکالمه فعلی پاک شد.',self.back())
        if action.startswith('thread:'):
            key=action[7:]
            if key=='new':
                if len(s['threads'])>=10: return tg.send(chat,'حداکثر ۱۰ مکالمه؛ یکی را حذف کن.')
                key=secrets.token_hex(4); s['threads'][key]={'name':'مکالمه '+str(len(s['threads'])+1),'history':[]}; s['thread']=key; s['mode']='chat'
            elif key=='delete':
                if s['thread']=='main': s['threads']['main']['history']=[]
                else: del s['threads'][s['thread']]; s['thread']='main'
            elif key in s['threads']: s['thread']=key; s['mode']='chat'
            self.save(chat,s); return self.threads(chat,s)
        if action.startswith('group:'): return self.group(chat,uid,s,action[6:],group)
        if action.startswith('admin:'): return self.admin(chat,uid,s,action[6:])
        if action.startswith('game:'): return self.game(chat,uid,s,action[5:])
        if action=='account':
            p=self.db.get('profile:'+str(uid),{}); u=self.db.get('usage:'+str(uid),{}); n=u.get('count',0) if u.get('day')==datetime.now(timezone.utc).date().isoformat() else 0
            return tg.send(chat,f'شناسه: {uid}\nنوع: {"VIP" if p.get("vip") else "عادی"}\nمصرف امروز: {n}\nمدل: {s["provider"]}\nشخصیت: {s["personality"]}',self.back())
        if action=='help': return self.help(chat)
    def game(self,chat,uid,s,action):
        if action=='score': return tg.send(chat,'امتیاز تو: '+str(self.db.get('score:'+str(uid),0)))
        if action=='truth': return tg.send(chat,random.choice(['حقیقت: بهترین خاطره این هفته‌ات چی بود؟','جرئت: یک جمله خنده‌دار بدون ایموجی بنویس.','حقیقت: چه مهارتی دوست داری یاد بگیری؟']))
        if action in ('quiz','riddle'):
            q,opts,correct=random.choice(QUESTIONS[:3] if action=='quiz' else QUESTIONS[3:]); token=secrets.token_hex(3); s['quiz']={'token':token,'correct':correct,'answered':False}; self.save(chat,s)
            return tg.send(chat,q,tg.keyboard([[(v,f'game:answer:{token}:{i}','primary')] for i,v in enumerate(opts)]))
        if action.startswith('answer:'):
            parts=action.split(':'); quiz=s.get('quiz',{})
            if len(parts)!=3 or quiz.get('token')!=parts[1] or quiz.get('answered'): return tg.send(chat,'این سؤال تمام شده است.')
            quiz['answered']=True; self.save(chat,s)
            if str(quiz['correct'])==parts[2]:
                with self.db.lock: self.db.put('score:'+str(uid),self.db.get('score:'+str(uid),0)+10)
                return tg.send(chat,'🎉 درست! ۱۰ امتیاز گرفتی.')
            return tg.send(chat,'❌ اشتباه بود.')
    def help(self,chat): tg.send(chat,'/start منو | /clear پاک کردن حافظه | /mode chat حالت | /id شناسه | /souri_on و /souri_off حالت گروه\nفایل‌ها حداکثر '+str(c.MAX_MEDIA//1024//1024)+' MB. ابزارهای AI فایل‌ها را برای پردازش به سرویس خارجی می‌فرستند. برای توقف پردازش گروه /souri_off. برای استفاده از تصویرسازی و حذف پس‌زمینه کلیدهای مربوط لازم‌اند.',self.back())
    def handle(self,update):
        if 'callback_query' in update: return self.callback(update['callback_query'])
        m=update.get('message',{}); chat=m.get('chat',{}).get('id'); sender=m.get('from',{}); uid=sender.get('id'); group=m.get('chat',{}).get('type') in ('group','supergroup')
        if not chat or not uid or sender.get('is_bot'): return
        if self.db.get('profile:'+str(uid),{}).get('blocked'): return
        if not group: self.db.touch(uid,sender.get('first_name',''))
        s=self.state(chat); text=(m.get('text') or m.get('caption') or '').strip(); cmd=text.split(maxsplit=1)[0].split('@')[0] if text else ''
        if group:
            if m.get('new_chat_members') and s.get('welcome'):
                names=', '.join(x.get('first_name','دوست') for x in m['new_chat_members'] if not x.get('is_bot'))
                if names: tg.send(chat,'👋 خوش اومدی '+names+'!')
                return
            if s.get('spam') and re.search(r'https?://|t\.me/|telegram\.me/',text,re.I) and not tg.admin(chat,uid):
                try: tg.call('deleteMessage',{'chat_id':chat,'message_id':m['message_id']})
                except tg.TelegramError: pass
                return
            if cmd in ('/souri_on','/souri_off','/souri_status'): return self.group(chat,uid,s,cmd[7:],True)
            if cmd=='/start': return tg.send(chat,'منوی گروه:',menu('group'))
            if cmd=='/id': return tg.send(chat,f'شناسه: {uid}')
            if cmd=='/help': return self.help(chat)
            if cmd=='/clear' and tg.admin(chat,uid): s['group_log']=[]; s['threads']={'main':{'name':'اصلی','history':[]}}; s['thread']='main'; self.save(chat,s); return tg.send(chat,'حافظه گروه پاک شد.')
            if not s.get('souri_enabled') or not text or text.startswith('/'): return
            s['group_log']=(s.get('group_log',[])+[sender.get('first_name','دوست')+': '+text[:500]])[-30:]; self.save(chat,s)
            replied=m.get('reply_to_message',{}).get('from',{}).get('id')==self.bot_id
            called=bool(re.search(r'ممد|mamad|spider',text,re.I)) or replied
            if called or (time.time()-s.get('last_spoke',0)>=900 and random.random()<.035):
                s['last_spoke']=time.time(); self.save(chat,s); return self.ask(chat,uid,s,sender.get('first_name','دوست')+': '+text,'group',reply=m['message_id'])
            return
        if cmd=='/start' or text=='🏠 منوی اصلی':
            s['mode']='chat'; s.pop('pending_admin',None); s.pop('broadcast_text',None); self.save(chat,s)
            if cmd=='/start' and not s.get('keyboard_cleared'):
                try:
                    tg.send(chat,'🕷️ ممد اسپایدر V3.1 آماده است.',{'remove_keyboard':True})
                    s['keyboard_cleared']=True; self.save(chat,s)
                except tg.TelegramError: pass
            return self.home(chat,uid)
        if cmd=='/help' or text=='❓ راهنما': return self.help(chat)
        if cmd=='/id': return tg.send(chat,str(uid))
        if cmd=='/clear' or text=='🧹 پاک‌کردن حافظه': s['threads'][s['thread']]['history']=[]; self.save(chat,s); return tg.send(chat,'حافظه مکالمه فعلی پاک شد.')
        if cmd=='/mode': return self.mode(chat,s,text.split(maxsplit=1)[1] if len(text.split())>1 else 'chat')
        if cmd=='/admin': return tg.send(chat,'پنل مدیریت',menu('admin')) if uid in c.ADMIN_IDS else None
        if text in LEGACY: return self.mode(chat,s,LEGACY[text])
        if text=='🎭 شخصیت': return tg.send(chat,'شخصیت:',menu('personality'))
        if text=='⚙️ تنظیمات': return tg.send(chat,'تنظیمات:',menu('settings'))
        if text=='🧰 ابزارها': return self.home(chat,uid)
        if uid in c.ADMIN_IDS and s.get('pending_admin') and text:
            action=s.pop('pending_admin'); self.save(chat,s)
            if action=='broadcast':
                s['broadcast_text']=text; self.save(chat,s); return tg.send(chat,'تأیید ارسال به کاربران خصوصی؟',tg.keyboard([[('ارسال','admin:confirm','success'),('لغو','admin:cancel','danger')]]))
            try: target=int(text)
            except ValueError: return tg.send(chat,'شناسه معتبر نیست؛ دوباره از پنل انتخاب کن.')
            with self.db.lock:
                p=self.db.get('profile:'+str(target),{}); p['blocked' if action in ('block','unblock') else 'vip']=action in ('block','vip'); self.db.put('profile:'+str(target),p)
            return tg.send(chat,'ذخیره شد.',menu('admin'))
        mode=s['mode']
        if mode=='personality' and text: s['personality']=text[:150]; s['mode']='chat'; self.save(chat,s); return tg.send(chat,'شخصیت ذخیره شد.',self.back())
        item=None; path=''
        if m.get('photo'): item=m['photo'][-1]; path='photo.jpg'
        else:
            for k in ('voice','audio','video','video_note','document','animation','sticker'):
                if m.get(k): item=m[k]; path=item.get('file_name',''); break
        try:
            if item:
                data,remote=tg.download(item); path=path or remote
                if mode in ('compress','mp3','png','jpg','sticker','removebg'):
                    if not self.quota(uid): return tg.send(chat,'سهمیه روزانه تمام شد.')
                    tg.send(chat,'⏳ در حال پردازش فایل...'); return media.transform(chat,data,path,mode)
                if mode=='extract':
                    if not self.quota(uid): return tg.send(chat,'سهمیه روزانه تمام شد.')
                    return tg.send(chat,media.extract(data,path))
                mime=media.mime(path)
                if mime.startswith(('image/','audio/','video/')) or mime=='application/pdf':
                    prompt=text or {'ocr':'تمام متن قابل خواندن را دقیق استخراج کن.','audio':'صوت را رونویسی کن و خلاصه بده.','video':'ویدیو را تحلیل کن.','file':'این فایل را تحلیل و خلاصه کن.'}.get(mode,'محتوای فایل را تحلیل کن.')
                    return self.ask(chat,uid,s,prompt,mode, (mime,data))
                content=media.extract(data,path); return self.ask(chat,uid,s,(text or 'فایل را تحلیل و خلاصه کن.')+'\n\n'+content,mode)
            if not text: return tg.send(chat,'متن یا فایل پشتیبانی‌شده بفرست.')
            if mode in ('generate','tts','pdf','docx'):
                if not self.quota(uid): return tg.send(chat,'سهمیه روزانه تمام شد.')
                tg.send(chat,'⏳ در حال آماده‌سازی...')
                if mode=='generate': return media.send_image(chat,ai.image(text))
                if mode=='tts': return media.tts(chat,text)
                return media.make_doc(chat,text,mode)
            if mode in MEDIA_MODES and mode not in ('image','audio','video','file','ocr'): return tg.send(chat,'لطفاً فایل مورد نظر را ارسال کن.')
            return self.ask(chat,uid,s,text)
        except (ValueError,ai.AIError,tg.TelegramError) as e: return tg.send(chat,'⚠️ '+str(e),self.back())
        except Exception as e:
            log.warning('Media/handler failed: %s',type(e).__name__); return tg.send(chat,'⚠️ پردازش ناموفق بود. فرمت فایل یا تنظیمات سرویس را بررسی کن.',self.back())
