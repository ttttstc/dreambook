import {readingEvents} from './reading-session.js';
const dialog=document.getElementById('account-dialog');
function openAccount(){readingEvents.dispatchEvent(new Event('pause-reading'));if(dialog&&!dialog.open)dialog.showModal();}
document.getElementById('account-open')?.addEventListener('click',openAccount);
document.getElementById('account-close')?.addEventListener('click',()=>dialog?.close());
document.getElementById('local-readers')?.addEventListener('click',()=>{dialog?.close();readingEvents.dispatchEvent(new CustomEvent('feature',{detail:'kids'}));});
document.getElementById('local-journey')?.addEventListener('click',()=>{dialog?.close();readingEvents.dispatchEvent(new CustomEvent('feature',{detail:'journey'}));});
if(!document.getElementById('gl'))for(const id of ['local-readers','local-journey']){const button=document.getElementById(id);if(button)button.hidden=true;}
window.addEventListener('local-storage-error',()=>{const status=document.getElementById('local-storage-status');if(status)status.textContent='浏览器存储不可用，当前修改只能保留到关闭页面。';});
