import io, mimetypes, os, subprocess, tempfile, threading, requests
from pathlib import Path
import config as c
from telegram import upload

heavy=threading.BoundedSemaphore(1)

def mime(path):
    ext=Path(path).suffix.lower()
    return {'.oga':'audio/ogg','.ogg':'audio/ogg','.opus':'audio/ogg','.m4a':'audio/mp4','.wav':'audio/wav','.mp3':'audio/mpeg','.mp4':'video/mp4','.mov':'video/quicktime','.webp':'image/webp','.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.pdf':'application/pdf'}.get(ext,mimetypes.guess_type(path)[0] or 'application/octet-stream')

def extract(data, path):
    ext=Path(path).suffix.lower()
    if ext=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(data)); text='\n'.join(p.extract_text() or '' for p in reader.pages[:80])
    elif ext=='.docx':
        from docx import Document
        d=Document(io.BytesIO(data)); text='\n'.join([p.text for p in d.paragraphs]+[' | '.join(cell.text for cell in row.cells) for table in d.tables for row in table.rows])
    elif ext in ('.txt','.md','.csv','.json','.py','.html','.js','.log','.xml','.yaml','.yml'):
        text=data.decode('utf-8-sig',errors='replace')
    else: raise ValueError('این فرمت برای استخراج متن پشتیبانی نمی‌شود.')
    if not text.strip(): raise ValueError('متنی استخراج نشد؛ برای PDF اسکن‌شده حالت تحلیل فایل را امتحان کن.')
    return text[:60000]+ ('\n[متن به ۶۰ هزار نویسه محدود شد]' if len(text)>60000 else '')

def make_doc(chat, text, mode):
    with tempfile.TemporaryDirectory() as d:
        if mode=='docx':
            from docx import Document
            from docx.oxml import OxmlElement
            from docx.oxml.ns import qn
            doc=Document()
            for line in text.splitlines():
                p=doc.add_paragraph(line); p.paragraph_format.alignment=2
                p._p.get_or_add_pPr().append(OxmlElement('w:bidi'))
                for r in p.runs:
                    r._r.get_or_add_rPr().append(OxmlElement('w:rtl'))
            path=Path(d)/'mamad.docx'; doc.save(path)
        else:
            from weasyprint import HTML
            import html
            path=Path(d)/'mamad.pdf'
            HTML(string='<html lang="fa" dir="rtl"><meta charset="utf-8"><style>@page{size:A4;margin:22mm}body{font-family:DejaVu Sans;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.8}</style><body>'+html.escape(text)+'</body></html>').write_pdf(str(path))
        upload(chat,path)

def run_ffmpeg(args):
    if not heavy.acquire(timeout=2): raise ValueError('ابزار رسانه مشغول است؛ کمی بعد دوباره امتحان کن.')
    try:
        p=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-threads','1']+args,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180)
        if p.returncode: raise ValueError('FFmpeg نتوانست فایل را تبدیل کند.')
    except FileNotFoundError: raise ValueError('FFmpeg نصب نیست.') from None
    except subprocess.TimeoutExpired: raise ValueError('پردازش فایل بیش از حد طول کشید.') from None
    finally: heavy.release()

def transform(chat,data,path,mode):
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/('input'+Path(path).suffix[:10]); src.write_bytes(data)
        if mode=='compress':
            dst=Path(d)/'compressed.mp4'; run_ffmpeg(['-i',str(src),'-vf','scale=trunc(iw*min(1\\,720/iw)/2)*2:-2','-c:v','libx264','-preset','veryfast','-crf','30','-threads','1','-c:a','aac','-b:a','80k','-movflags','+faststart',str(dst)])
            if dst.stat().st_size>=len(data): raise ValueError('نسخه فشرده کوچک‌تر نشد؛ فایل اصلی احتمالاً از قبل فشرده است.')
        elif mode=='mp3':
            dst=Path(d)/'audio.mp3'; run_ffmpeg(['-i',str(src),'-vn','-c:a','libmp3lame','-b:a','128k',str(dst)])
        elif mode in ('png','jpg','sticker'):
            from PIL import Image,ImageOps
            Image.MAX_IMAGE_PIXELS=25000000
            with Image.open(src) as im:
                im=ImageOps.exif_transpose(im)
                if mode=='sticker':
                    im=im.convert('RGBA'); im.thumbnail((512,512)); canvas=Image.new('RGBA',(512,512)); canvas.paste(im,((512-im.width)//2,(512-im.height)//2)); dst=Path(d)/'sticker.webp'; canvas.save(dst,quality=75,method=4)
                    if dst.stat().st_size>512*1024: canvas.save(dst,quality=45,method=4)
                    return upload(chat,dst,'sendSticker','sticker')
                dst=Path(d)/('image.'+mode); im.convert('RGB' if mode=='jpg' else 'RGBA').save(dst)
        elif mode=='removebg':
            if not c.REMOVE_BG_KEY: raise ValueError('REMOVE_BG_API_KEY تنظیم نشده است.')
            try:
                r=requests.post('https://api.remove.bg/v1.0/removebg',headers={'X-Api-Key':c.REMOVE_BG_KEY},files={'image_file':('image'+src.suffix,data)},data={'size':'auto'},timeout=90)
            except requests.RequestException: raise ValueError('ارتباط با سرویس حذف پس‌زمینه ناموفق بود.') from None
            if r.status_code!=200: raise ValueError(f'سرویس حذف پس‌زمینه: HTTP {r.status_code}')
            dst=Path(d)/'transparent.png'; dst.write_bytes(r.content)
        else: raise ValueError('تبدیل ناشناخته')
        upload(chat,dst)

def tts(chat,text):
    # gTTS does not reliably support Persian. edge-tts supports Persian neural voices.
    import asyncio, edge_tts
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'voice.mp3'
        asyncio.run(asyncio.wait_for(edge_tts.Communicate(text[:2500],'fa-IR-DilaraNeural').save(str(path)),timeout=60))
        upload(chat,path,'sendAudio','audio')

def send_image(chat, data):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'mamad.png'; p.write_bytes(data); upload(chat,p,'sendPhoto','photo')
