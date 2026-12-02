'use strict';
const $=id=>document.getElementById(id);
const decode=s=>{const a=atob(s.trim()), b=new Uint8Array(a.length);for(let i=0;i<a.length;i++)b[i]=a.charCodeAt(i);return b};
const payload=JSON.parse(new TextDecoder().decode(decode($('archive-data').textContent)));
const urls=new Map();
function blobURL(id){if(!urls.has(id)){let a=payload.attachments.find(x=>x.id===id);if(!a)throw Error('Attachment missing');urls.set(id,URL.createObjectURL(new Blob([decode(a.data)],{type:a.mime})));}return urls.get(id)}
function downloadBytes(url,name){let a=document.createElement('a');a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove()}
function toast(s){$('toast').textContent=s;$('toast').style.display='block';clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>$('toast').style.display='none',1700)}
async function copyText(s){try{if(navigator.clipboard){await navigator.clipboard.writeText(s);toast('已复制');return}}catch(e){}let t=document.createElement('textarea');t.value=s;document.body.append(t);t.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}t.remove();toast(ok?'已复制':'复制失败，请手动选择文字')}
function theme(t){document.documentElement.dataset.theme=t;try{localStorage.setItem('offline-chat-theme',t)}catch(e){}}
try{theme(localStorage.getItem('offline-chat-theme')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'))}catch(e){}
$('theme').addEventListener('click',()=>theme(document.documentElement.dataset.theme==='dark'?'light':'dark'));
$('nav-toggle').addEventListener('click',()=>$('sidebar').classList.toggle('show'));
$('sidebar').addEventListener('click',e=>{if(e.target.closest('a'))$('sidebar').classList.remove('show')});
$('print').addEventListener('click',()=>window.print());
$('source').addEventListener('click',()=>{let u=URL.createObjectURL(new Blob([payload.source],{type:'application/json;charset=utf-8'}));downloadBytes(u,'conversation.source.json');setTimeout(()=>URL.revokeObjectURL(u),1000)});
function closePDF(){$('pdfmodal').classList.remove('open');$('pdfviewer').src='about:blank'}
$('pdfclose').addEventListener('click',closePDF);$('pdfmodal').addEventListener('click',e=>{if(e.target===$('pdfmodal'))closePDF()});document.addEventListener('keydown',e=>{if(e.key==='Escape'){closePDF();$('sidebar').classList.remove('show')}});
document.addEventListener('click',e=>{let b=e.target.closest('button[data-action]');if(!b)return;let action=b.dataset.action,id=b.dataset.id;try{if(action==='copy'){copyText(payload.messages[Number(id)].content)}else if(action==='download'){const a=payload.attachments.find(x=>x.id===id);downloadBytes(blobURL(id),a.name)}else if(action==='pdf'){const a=payload.attachments.find(x=>x.id===id);$('pdfname').textContent=a.name+' · PDF 第 '+(b.dataset.page||'1')+' 页';$('pdfdownload').dataset.id=id;$('pdfviewer').src=blobURL(id)+'#page='+(b.dataset.page||'1');$('pdfmodal').classList.add('open')}}catch(err){toast(String(err))}});
let hits=[],index=0,last='';
function clearHits(){document.querySelectorAll('mark.hit').forEach(m=>{let p=m.parentNode;m.replaceWith(document.createTextNode(m.textContent));p.normalize()});hits=[];index=0}
function showHit(){hits.forEach(h=>h.classList.remove('search-current'));if(hits.length){hits[index].classList.add('search-current');hits[index].scrollIntoView({block:'center'});$('searchcount').textContent=`${index+1}/${hits.length}`}else $('searchcount').textContent=last?'0 处':''}
function search(){clearHits();last=$('searchbox').value.trim();if(!last){showHit();return}const q=last.toLowerCase();const walker=document.createTreeWalker(document.querySelector('.main'),NodeFilter.SHOW_TEXT,{acceptNode(n){return n.parentElement.closest('svg,mjx-container,script,style,button,mark,.notice,textarea,input,select,option,output')?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT}});let ns=[];while(walker.nextNode())ns.push(walker.currentNode);for(const n of ns){let s=n.textContent,low=s.toLowerCase(),i=low.indexOf(q);if(i<0)continue;let f=document.createDocumentFragment(),start=0;while(i>=0){f.append(s.slice(start,i));let m=document.createElement('mark');m.className='hit';m.textContent=s.slice(i,i+last.length);f.append(m);hits.push(m);start=i+last.length;i=low.indexOf(q,start)}f.append(s.slice(start));n.replaceWith(f)}showHit()}
$('searchbox').addEventListener('change',()=>{if($('searchbox').value.trim()!==last)search()});$('searchbox').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();if($('searchbox').value.trim()!==last)search();else if(hits.length){index=(index+1)%hits.length;showHit()}}});
window.addEventListener('unload',()=>urls.forEach(u=>URL.revokeObjectURL(u)));
