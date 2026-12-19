"""Import old JSON into empty V3 chat entries. Never overwrites existing entries."""
import json,sys
from database import Store
from bot import Bot
if len(sys.argv)!=2: raise SystemExit('python migrate_v2.py path/to/mamad_spider_v2.json')
db=Store(); bot=Bot(db); n=0
with open(sys.argv[1],encoding='utf-8') as f: old=json.load(f)
for chat,v in old.items():
    if db.get('chat:'+str(chat)) is not None: continue
    s=bot.state(chat); s['personality']=v.get('personality',s['personality']); s['mode']='chat'
    s['threads']['main']['history']=[{'role':'assistant' if x.get('role')=='model' else 'user','text':str(x.get('text',''))[:12000]} for x in v.get('history',[])][-48:]
    # Group collection is off until explicitly enabled again.
    bot.save(chat,s); n+=1
print('Imported chats:',n)
