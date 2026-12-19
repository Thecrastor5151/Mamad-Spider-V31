import asyncio, json, re, secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
import config as c
import telegram as tg
from runner import Runner, polling

@asynccontextmanager
async def lifespan(app):
    if not c.TOKEN: raise RuntimeError('BOT_TOKEN missing')
    if not c.PUBLIC_URL.startswith('https://') or not re.fullmatch(r'[A-Za-z0-9_-]{1,256}',c.WEBHOOK_SECRET): raise RuntimeError('PUBLIC_URL (HTTPS) and WEBHOOK_SECRET required')
    runner=await asyncio.to_thread(Runner)
    app.state.runner=runner
    try:
        await asyncio.to_thread(runner.identify)
        await asyncio.to_thread(tg.call,'setWebhook',{'url':c.PUBLIC_URL+'/webhook','secret_token':c.WEBHOOK_SECRET,'allowed_updates':['message','callback_query'],'drop_pending_updates':False})
        runner.start()
        yield
    finally: await asyncio.to_thread(runner.close)

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
@app.get('/')
@app.get('/health')
def health(): return {'status':'ok','bot':'Mamad Spider V3.1 Turbo'}
@app.post('/webhook')
async def webhook(request:Request):
    if not secrets.compare_digest(request.headers.get('X-Telegram-Bot-Api-Secret-Token',''),c.WEBHOOK_SECRET): raise HTTPException(403)
    body=await request.body()
    if len(body)>1024*1024: raise HTTPException(413)
    try:
        update=json.loads(body)
        if not isinstance(update.get('update_id'),int): raise ValueError()
    except (ValueError,AttributeError): raise HTTPException(400)
    await asyncio.to_thread(request.app.state.runner.enqueue,update)
    return {'ok':True}

if __name__=='__main__': polling()
