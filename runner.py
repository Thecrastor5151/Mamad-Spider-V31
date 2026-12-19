"""Shared single-process queue for Render webhook and local polling."""
import json, logging, time, threading
from concurrent.futures import ThreadPoolExecutor
import config as c
from database import Store
from bot import Bot
import telegram as tg

logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
log=logging.getLogger('mamad')

class Runner:
    def __init__(self):
        self.db=Store()
        self.bot=Bot(self.db)
        self.pool=ThreadPoolExecutor(max_workers=c.WORKERS)
        self.stop=threading.Event()
        self.wake=threading.Event()
        self.active={}
        self.thread=None

    def enqueue(self, update):
        self.db.enqueue(update)
        self.wake.set()

    def process(self,uid,chat,payload):
        started=time.monotonic()
        try: self.bot.handle(json.loads(payload))
        except tg.TelegramError as e: log.warning('Update %s Telegram: %s',uid,e)
        except Exception as e: log.warning('Update %s failed: %s',uid,type(e).__name__)
        # Never log user content, tokens, or request URLs.
        self.db.finish(uid)
        log.info('Update %s processed in %.2fs',uid,time.monotonic()-started)

    def dispatch(self):
        while not self.stop.is_set():
            self.wake.clear()
            try:
                for chat,f in list(self.active.items()):
                    if f.done():
                        del self.active[chat]
                        try: f.result()
                        except Exception as e: log.warning('Queue error: %s',type(e).__name__)
                capacity=c.WORKERS-len(self.active)
                if capacity:
                    for uid,chat,payload in self.db.pending(self.active,capacity):
                        f=self.pool.submit(self.process,uid,chat,payload)
                        self.active[chat]=f
                        f.add_done_callback(lambda _: self.wake.set())
            except Exception as e: log.warning('Dispatcher error: %s',type(e).__name__)
            # Immediate wake on new update/completion; periodic check for recovery.
            self.wake.wait(1 if self.active else 3)

    def identify(self):
        me=tg.call('getMe')
        self.bot.bot_id=me['id']; self.bot.username=me.get('username','')
        log.info('Telegram identity verified; provider=%s; model=%s',c.DEFAULT_PROVIDER,c.GROQ_MODEL)

    def start(self):
        self.thread=threading.Thread(target=self.dispatch,daemon=True)
        self.thread.start()
        log.info('Dispatcher ready (%s workers)',c.WORKERS)

    def close(self):
        self.stop.set(); self.wake.set()
        if self.thread: self.thread.join()
        self.pool.shutdown(wait=True)


def polling():
    if not c.TOKEN: raise SystemExit('BOT_TOKEN missing')
    runner=Runner()
    try:
        runner.identify()
        tg.call('deleteWebhook',{'drop_pending_updates':False})
        runner.start()
        log.info('Polling ready; send /start in Telegram')
        offset=0
        while True:
            try:
                for update in tg.call('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':['message','callback_query']},timeout=35):
                    runner.enqueue(update)
                    offset=update['update_id']+1
            except tg.TelegramError as e:
                log.warning('Polling: %s',e)
                time.sleep(3)
            except Exception as e:
                log.warning('Polling queue: %s',type(e).__name__)
                time.sleep(3)
    except KeyboardInterrupt: log.info('Stopping')
    except tg.TelegramError as e: log.error('Startup: %s',e)
    finally: runner.close()
