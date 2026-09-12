export const readingStoreEvents = new EventTarget();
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
