"""Prepare an editable local copy; preserve manually changed generated files."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
STATE = ROOT / ".local-prepare-state.json"
TEXT = {".html", ".css", ".js", ".json", ".svg", ".xml", ".txt"}

def digest(data):
    return hashlib.sha256(data).hexdigest()

STORE = r'''export const readingStoreEvents = new EventTarget();
const storageKey='dreambook-local-reading-v1';
export const isReadingKey=key=>/^storylight-(?:profiles|progress|(?:progress|souvenirs):[a-zA-Z0-9-]{1,64})$/.test(key);
let values={};
try { const saved=JSON.parse(localStorage.getItem(storageKey)||'{}');if(saved&&typeof saved==='object'&&!Array.isArray(saved))values=Object.fromEntries(Object.entries(saved).filter(([key,value])=>isReadingKey(key)&&typeof value==='string')); } catch {}
function persist(){
  try { localStorage.setItem(storageKey,JSON.stringify(values)); }
  catch { window.dispatchEvent(new Event('local-storage-error')); }
}
export function replaceReadingStore(userId,data={}) {
  values=Object.fromEntries(Object.entries(data).filter(([key,value])=>isReadingKey(key)&&typeof value==='string'));persist();
}
export function readingSnapshot(){return {...values};}
export const readingStore={
  getItem(key){return values[key]??null;},
  setItem(key,value){if(!isReadingKey(key))return;values[key]=String(value);persist();readingStoreEvents.dispatchEvent(new Event('change'));},
  removeItem(key){if(!isReadingKey(key))return;delete values[key];persist();readingStoreEvents.dispatchEvent(new Event('change'));}
};
'''
ACCOUNT = r'''import {readingEvents} from './reading-session.js';
const dialog=document.getElementById('account-dialog');
function openAccount(){readingEvents.dispatchEvent(new Event('pause-reading'));if(dialog&&!dialog.open)dialog.showModal();}
document.getElementById('account-open')?.addEventListener('click',openAccount);
document.getElementById('account-close')?.addEventListener('click',()=>dialog?.close());
document.getElementById('local-readers')?.addEventListener('click',()=>{dialog?.close();readingEvents.dispatchEvent(new CustomEvent('feature',{detail:'kids'}));});
document.getElementById('local-journey')?.addEventListener('click',()=>{dialog?.close();readingEvents.dispatchEvent(new CustomEvent('feature',{detail:'journey'}));});
if(!document.getElementById('gl'))for(const id of ['local-readers','local-journey']){const button=document.getElementById(id);if(button)button.hidden=true;}
window.addEventListener('local-storage-error',()=>{const status=document.getElementById('local-storage-status');if(status)status.textContent='浏览器存储不可用，当前修改只能保留到关闭页面。';});
'''
ACCOUNT_HTML = '''<dialog id="account-dialog" class="panel-shell folio-dialog" aria-labelledby="account-title">
<button id="account-close" class="folio-close" aria-label="Close">×</button>
<h2 id="account-title">本地模式 · Local mode</h2>
<p id="account-intro">档案、阅读进度和收藏保存在当前浏览器中。免费前三本可离线阅读；这里没有云账户、同步或会员购买。</p>
<p id="account-identity" hidden>本地浏览器档案 · 无云端同步</p>
<p id="local-storage-status" role="status">清除浏览器数据会清除本地记录。</p>
<div class="panel-actions"><button id="local-readers" class="pill-button">阅读档案 / Readers</button><button id="local-journey" class="pill-button">阅读收藏 / Collection</button></div>
<p><a href="/">返回本地书架 / Bookshelf</a></p>
</dialog>'''
PRICING_HTML = '''<dialog id="pricing-dialog" class="panel-shell folio-dialog pricing-dialog" aria-labelledby="pricing-dialog-title">
<button class="folio-close" onclick="this.closest('dialog').close()" aria-label="Close">×</button>
<h2 id="pricing-dialog-title">此书需要原站授权</h2>
<p>本地模式只包含公开的前三本完整故事。付费故事的正文、配音和场景未下载，也未解锁。</p>
<p id="pricing-notice" role="status">会员购买与支付在本地项目中停用。</p>
</dialog>'''

def adapt(relative, data, urls):
    if relative.suffix not in TEXT:
        return data
    text=data.decode('utf-8-sig')
    for source, target in sorted(urls.items(),key=lambda pair:len(pair[0]),reverse=True):
        text=text.replace(source,target)
    name=relative.as_posix()
    if name=='src/runtime-config.js':
        text='export default {assetEndpoint:"",assetRevision:"local"};\n'
    elif name=='src/service-config.js':
        text='export default {supabaseUrl:"",supabasePublicKey:"",siteUrl:""};\n'
    elif name=='src/account.js':
        text=ACCOUNT
    elif name=='src/analytics.js':
        text='// Local mode: analytics disabled.\n'
    elif name=='src/reading-store.js':
        text=STORE
    elif name=='src/reading-session.js':
        text += '''\n// Device identity enables local profiles without granting membership.\nsetReadingUser({id:'local-device'});\nreadingSession.localMode=true;\nreadingSession.syncReady=true;\nreadingSession.authorizeBook=async id=>{if(!isFreeBook(id))throw Object.assign(new Error('此书未包含在本地公开内容中。'),{status:403});};\n'''
    if relative.suffix=='.html':
        text=re.sub(r'<link\b[^>]*rel=["\'](?:preconnect|dns-prefetch)["\'][^>]*>', '', text)
        text=re.sub(r'<dialog\b[^>]*id="account-dialog"[\s\S]*?</dialog>',ACCOUNT_HTML,text)
        text=re.sub(r'<dialog\b[^>]*id="pricing-dialog"[\s\S]*?</dialog>',PRICING_HTML,text)
        text=text.replace('>Parent account</button>', '>本地模式</button>')
        text=re.sub(r',\s*"@supabase/supabase-js"\s*:\s*"[^"]+"', '',text)
        text=re.sub(r'(data-plan="[^"]+")',r'\1 disabled title="本地模式不支持购买"',text)
        if not re.search(r'<script\b[^>]*src=["\'][^"\']*main\.js',text):
            text=re.sub(r'(<main\b[^>]*>)',r'\1<p class="local-copy-notice" role="note" style="padding:16px;background:#fff3cb;color:#342738">本地资料副本：以下保留原站说明。档案、进度和收藏仅保存在当前浏览器；无云账户、同步或会员购买。</p>',text,count=1)
    return text.encode('utf-8')

def prepare():
    manifest=json.loads((ROOT/'download-manifest.json').read_text(encoding='utf-8-sig'))
    urls={item['url']:'/'+Path(item['localPath']).relative_to('upstream').as_posix() for item in manifest['assets'] if item.get('localPath') and (ROOT/item['localPath']).is_file()}
    for item in manifest['assets']:
        source=urlsplit(item['url'])
        if source.netloc=='storycomet.app' and str(item.get('localPath','')).endswith('.html'):
            urls[item['url']]=(source.path or '/')+('?' + source.query if source.query else '')
    urls['https://storycomet.app/']='/'
    urls['https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/']='/vendor/cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/'
    old=json.loads(STATE.read_text()) if STATE.exists() else {}
    changed={};conflicts=[];count=0
    def install(relative,content):
        nonlocal count
        target=APP/relative;key=relative.as_posix()
        wanted=digest(content)
        if target.exists() and digest(target.read_bytes()) not in {old.get(key),wanted}:
            conflicts.append(key);return
        if not target.exists() or digest(target.read_bytes())!=wanted:
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        changed[key]=wanted;count+=1
    for source in (ROOT/'upstream').rglob('*'):
        if not source.is_file():continue
        relative=source.relative_to(ROOT/'upstream')
        install(relative,adapt(relative,source.read_bytes(),urls))
    APP.mkdir(exist_ok=True)
    install(Path('package.json'),b'{"type":"module","private":true}\n')
    STATE.write_text(json.dumps({**old,**changed},indent=2))
    print(f'Prepared {count} files in app/. Local edits are preserved.')
    if conflicts:
        raise SystemExit('Not overwritten (local edits): '+', '.join(conflicts))

def check():
    assert (APP/'index.html').is_file(), 'Run npm run prepare first'
    for name in ['src/account.js','src/reading-session.js','src/reading-store.js','src/runtime-config.js']:
        subprocess.run(['node','--check',str(APP/name)],check=True)
    assert 'assetEndpoint:""' in (APP/'src/runtime-config.js').read_text()
    assert 'isFreeBook' in (APP/'src/reading-session.js').read_text()
    assert 'localStorage' in (APP/'src/reading-store.js').read_text()
    assert 'supabase' not in (APP/'src/account.js').read_text().lower()
    code='''import assert from 'node:assert/strict';
globalThis.localStorage={data:new Map(),getItem(k){return this.data.get(k)??null},setItem(k,v){this.data.set(k,v)}};
const store=await import('./src/reading-store.js');
store.readingStore.setItem('storylight-progress:reader','{"page":2}');
store.readingStore.setItem('invalid-key','ignored');
const fresh=await import('./src/reading-store.js?reload');
assert.equal(fresh.readingStore.getItem('storylight-progress:reader'),' {"page":2}'.trim());
assert.equal(fresh.readingStore.getItem('invalid-key'),null);
fresh.readingStore.removeItem('storylight-progress:reader');
assert.equal(JSON.parse(localStorage.getItem('dreambook-local-reading-v1'))['storylight-progress:reader'],undefined);
const session=await import('./src/reading-session.js');
assert.equal(session.readingSession.membership,null);
assert.equal(session.canReadBook('otto-shy-moon'),true);
assert.equal(session.canReadBook('pim-big-wish'),false);
await assert.rejects(session.readingSession.authorizeBook('pim-big-wish'),error=>error.status===403);
assert.equal(await session.requestReadingFeature('quiz'),true);
'''
    subprocess.run(['node','--input-type=module'],input=code,text=True,cwd=APP,check=True)
    print('Local adapters: syntax, offline configuration, persistence, and paid gate OK')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    check() if args.check else prepare()
