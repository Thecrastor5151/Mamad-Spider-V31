import json, logging, requests, time, threading
import config as c

class TelegramError(Exception): pass

_local = threading.local()
def session():
    if not hasattr(_local, 'session'): _local.session = requests.Session()
    return _local.session

def call(method, payload=None, files=None, timeout=15):
    if not c.TOKEN: raise TelegramError('BOT_TOKEN missing')
    try:
        r = session().post(f'https://api.telegram.org/bot{c.TOKEN}/{method}', data=payload if files else None, json=None if files else payload, files=files, timeout=timeout)
        data = r.json()
        if data.get('ok'): return data['result']
        if r.status_code == 429 and method not in ('sendChatAction','answerCallbackQuery'):
            delay = min(10, int(data.get('parameters',{}).get('retry_after',1)))
            time.sleep(delay)
            if files:
                for item in files.values():
                    if hasattr(item[1], 'seek'): item[1].seek(0)
            r = session().post(f'https://api.telegram.org/bot{c.TOKEN}/{method}', data=payload if files else None, json=None if files else payload, files=files, timeout=timeout)
            data = r.json()
            if data.get('ok'): return data['result']
        raise TelegramError(f'{method}: HTTP {r.status_code}')
    except (requests.RequestException, ValueError):
        raise TelegramError(f'{method}: connection error') from None

def keyboard(rows, inline=True):
    out=[]
    for row in rows:
        buttons=[]
        for label, action, color in row:
            b={'text':label}
            if inline: b['callback_data']=action
            if color: b['style']=color
            buttons.append(b)
        out.append(buttons)
    return {'inline_keyboard':out} if inline else {'keyboard':out,'resize_keyboard':True,'is_persistent':True}

def send(chat, text, markup=None, reply=None):
    text=str(text or 'پاسخی دریافت نشد.')
    last=None
    # Telegram counts UTF-16 units; 1900 codepoints is safe even with emoji.
    chunks=[]
    while text:
        n=min(len(text), 1900)
        if n<len(text):
            split=text.rfind('\n',0,n)
            if split>n//2: n=split+1
        chunks.append(text[:n]); text=text[n:]
    for i, chunk in enumerate(chunks):
        p={'chat_id':chat,'text':chunk,'link_preview_options':{'is_disabled':True}}
        if i==0 and reply: p['reply_parameters']={'message_id':reply,'allow_sending_without_reply':True}
        if i==len(chunks)-1 and markup: p['reply_markup']=markup
        last=call('sendMessage',p)
    return last

def typing(chat):
    try: call('sendChatAction',{'chat_id':chat,'action':'typing'},timeout=(3,3))
    except TelegramError: pass

def download(item):
    if item.get('file_size',0)>c.MAX_MEDIA: raise ValueError(f'حداکثر حجم ورودی {c.MAX_MEDIA//1024//1024} مگابایت است.')
    path=call('getFile',{'file_id':item['file_id']})['file_path']
    try:
        with requests.get(f'https://api.telegram.org/file/bot{c.TOKEN}/{path}',stream=True,timeout=60) as r:
            r.raise_for_status(); data=bytearray()
            for part in r.iter_content(65536):
                data.extend(part)
                if len(data)>c.MAX_MEDIA: raise ValueError('حجم فایل بیش از حد مجاز است.')
        return bytes(data),path
    except requests.RequestException: raise TelegramError('download failed') from None

def upload(chat, path, method='sendDocument', field='document'):
    import os
    if os.path.getsize(path)>49*1024*1024: raise ValueError('حجم خروجی برای API معمولی تلگرام زیاد است.')
    with open(path,'rb') as f: return call(method,{'chat_id':chat}, {field:(os.path.basename(path),f)}, timeout=120)

def admin(chat, uid):
    try: return call('getChatMember',{'chat_id':chat,'user_id':uid})['status'] in ('administrator','creator')
    except TelegramError: return False
