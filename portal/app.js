(async()=>{
const $=id=>document.getElementById(id);
const grid=$('grid'),empty=$('empty'),q=$('q'),chipsEl=$('chips'),typesEl=$('types'),modesEl=$('modes'),themesEl=$('themes'),statsEl=$('stats');
const root=document.documentElement,KEY='media-theme',IMG='https://image.tmdb.org/t/p/w342';
const ST={want:'Will ich sehen',watching:'Schaue ich',seen:'Gesehen'},TY={movie:'Film',tv:'Serie'};
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const safeUrl=u=>{try{return new URL(u).protocol==='https:'?u:null}catch(e){return null}};
const poster=p=>{if(typeof p!=='string'||!p)return null;if(/^[/][A-Za-z0-9_.-]+[.](jpg|jpeg|png|webp)$/i.test(p))return IMG+p;return safeUrl(p)};
const link=(cls,label,href)=>{const a=el('a',cls,label);a.href=href;a.rel='noopener noreferrer';a.target='_blank';return a};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const jget=async u=>{const r=await fetch(u,{cache:'no-store'});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||('Fehler '+r.status));return j};
let csrf=null;
const api=async(m,u,b)=>{const o={method:m,headers:{'X-CSRF-Token':csrf||''}};if(b!==undefined){o.headers['Content-Type']='application/json';o.body=JSON.stringify(b)}const r=await fetch(u,o);const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||('Fehler '+r.status));return j};
let data={settings:{},themes:[],items:[],config:{}};
try{data=await jget('/api/public')}catch(e){}
const S=data.settings||{},themes=data.themes||[],cfg=data.config||{};let items=data.items||[];
try{const r=await fetch('/api/admin/state',{cache:'no-store'});if(r.ok)csrf=(await r.json()).csrf}catch(e){}
SG.applySettings(root,S);
if(S.siteTitle){$('brand').textContent=S.siteTitle;document.title=S.siteTitle}
if(typeof S.kicker==='string')$('kicker').textContent=S.kicker;
if(typeof S.lead==='string')$('lead').textContent=S.lead;
if(csrf){$('admlink').textContent='⚙ Admin (angemeldet)';const nb=$('newbtn');nb.hidden=false;nb.addEventListener('click',()=>editor(null));const sb=$('syncbtn');sb.hidden=false;sb.addEventListener('click',()=>syncAll(sb))}
function setTheme(id,persist){const t=themes.find(x=>x.id===id)||themes.find(x=>x.id===S.defaultTheme)||themes[0];if(!t)return;SG.applyTheme(root,t);if(persist){try{localStorage.setItem(KEY,t.id)}catch(e){}}themesEl.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.t===t.id)))}
themesEl.hidden=S.themeSwitcher===false;
for(const t of themes){const b=el('button');b.type='button';b.dataset.t=t.id;b.title=t.label;b.setAttribute('aria-label','Theme '+t.label);b.style.setProperty('--c',SG.swatch(t));b.addEventListener('click',()=>setTheme(t.id,true));themesEl.append(b)}
let saved=null;try{saved=localStorage.getItem(KEY)}catch(e){}
setTheme(S.themeSwitcher===false?S.defaultTheme:(saved||S.defaultTheme),false);
const stat=(n,l)=>{const d=el('div','stat');d.append(el('b',null,String(n)),el('span',null,l));return d};
function stats(){statsEl.replaceChildren(stat(items.length,'Titel'),stat(items.filter(i=>i.status==='want').length,'Will ich sehen'),stat(items.filter(i=>i.status==='seen').length,'Gesehen'))}
let mode='coll',status='',type='',timer=null;
const MODES=[['coll','Sammlung'],['tmdb','Film/Serie finden'],['epg','EPG']];
const PLACE={coll:'In der Sammlung suchen...',tmdb:'Titel suchen (z.B. Dune)...',epg:'Wann laeuft...? (TV-Programm)'};
function renderModes(){modesEl.replaceChildren();for(const [m,l] of MODES){const b=el('button',null,l);b.type='button';b.setAttribute('aria-pressed',String(m===mode));b.addEventListener('click',()=>{q.value='';setMode(m)});modesEl.append(b)}}
function renderChips(){chipsEl.replaceChildren();for(const [k,l] of [['','Alle'],...Object.entries(ST)]){const b=el('button',null,l);b.type='button';b.setAttribute('aria-pressed',String(k===status));b.addEventListener('click',()=>{status=k;renderChips();go()});chipsEl.append(b)}
typesEl.replaceChildren();for(const [k,l] of [['','Alle Typen'],['movie','Filme'],['tv','Serien']]){const b=el('button',null,l);b.type='button';b.setAttribute('aria-pressed',String(k===type));b.addEventListener('click',()=>{type=k;renderChips();go()});typesEl.append(b)}}
function setMode(m){mode=m;renderModes();q.placeholder=PLACE[m];chipsEl.hidden=m!=='coll';typesEl.hidden=m==='epg';go()}
function note(t){grid.replaceChildren();empty.textContent=t;empty.hidden=false}
const fmt=s=>new Date(s*1000).toLocaleString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
const qsFor=i=>'type='+i.type+(i.tmdbId?'&id='+i.tmdbId:'&title='+encodeURIComponent(i.title)+(/^[0-9]{4}$/.test(i.year||'')?'&year='+i.year:''));
const todayS=()=>new Date().toISOString().slice(0,10);
const fmtD=s=>s.slice(8,10)+'.'+s.slice(5,7)+'.'+s.slice(0,4);
function whereText(d){const p=[];
  if(d.cinema){if(d.cinema>todayS())p.push('Kinostart '+fmtD(d.cinema));else if(!(d.flatrate.length||d.rent.length||d.buy.length||d.ads.length)&&(Date.now()-new Date(d.cinema))/864e5<=100)p.push('Aktuell im Kino (seit '+fmtD(d.cinema)+')')}
  if(d.flatrate.length)p.push('Stream: '+d.flatrate.join(', '));
  if(d.ads.length)p.push('Gratis: '+d.ads.join(', '));
  if(d.rent.length)p.push('Leihen: '+d.rent.join(', '));
  if(d.buy.length)p.push('Kaufen: '+d.buy.join(', '));
  return p.join(' | ')}
const PK='mt-poster2:',pend=new Map();let pbusy=false;
const lsGet=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
const lsSet=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
const posterKey=i=>PK+i.type+':'+i.title.toLowerCase()+':'+(i.year||'');
function mkImg(i,path){const p=poster(path);if(!p)return null;const im=el('img');im.loading='lazy';im.decoding='async';im.referrerPolicy='no-referrer';im.alt='Poster '+i.title;im.src=p;return im}
async function findPoster(i){
  const via=async t=>{const d=await jget('/api/tmdb/where?type='+i.type+(i.tmdbId?'&id='+i.tmdbId:'&title='+encodeURIComponent(t)+(/^[0-9]{4}$/.test(i.year||'')?'&year='+i.year:'')));return d.found&&d.poster?d.poster:null};
  if(i.tmdbId)return await via(i.title);
  const m=i.title.match(/^(.*?)[ ]*[(]([^)]+)[)][ ]*$/);
  const qs=[m&&m[1].length>=2?m[1]:i.title];if(m&&m[2].length>=2)qs.push(m[2]);
  for(const s of qs){const p=await via(s);if(p)return p;await sleep(1500)}
  return null}
async function pump(){if(pbusy)return;pbusy=true;
  while(pend.size){const [k,t]=pend.entries().next().value;
    try{const p=await findPoster(t.i);lsSet(k,p||('-'+Date.now()));pend.delete(k);
      if(p){t.cbs.forEach(f=>f(p));if(csrf&&t.i.id){try{await api('PUT','/api/admin/items/'+encodeURIComponent(t.i.id),{poster:p});t.i.poster=p}catch(e){}}}}
    catch(e){if(/nicht konfiguriert/.test(e.message)){pend.clear();break}pend.delete(k);if(/Zu viele/.test(e.message))await sleep(20000)}
    await sleep(2000)}
  pbusy=false}
function queuePoster(i,done){if(!cfg.tmdb)return;const k=posterKey(i),c=lsGet(k);
  if(c){if(c[0]!=='-'){done(c);return}if(Date.now()-Number(c.slice(1))<864e5)return}
  const t=pend.get(k);if(t){t.cbs.push(done);return}
  pend.set(k,{i,cbs:[done]});pump()}
async function adopt(i,d,txt){const body={tmdbId:d.tmdbId,rating:d.rating,genres:d.genres||[]};
  if(!i.poster&&d.poster)body.poster=d.poster;
  if(!i.year&&d.year)body.year=d.year;
  if(!i.overview&&d.overview)body.overview=d.overview;
  if(txt)body.note=txt.slice(0,200);
  await api('PUT','/api/admin/items/'+encodeURIComponent(i.id),body);Object.assign(i,body)}
async function where(i,box){box.hidden=false;box.replaceChildren(el('small',null,'Suche...'));
  try{const d=await jget('/api/tmdb/where?'+qsFor(i));box.replaceChildren();
    if(!d.found){box.append(el('small',null,'Bei TMDB nicht gefunden.'));return}
    box.append(el('div',null,'Treffer: '+d.title+(d.year?' ('+d.year+')':'')));
    const txt=whereText(d);const l=el('div');l.append(el('b',null,'Läuft: '),document.createTextNode(txt||('aktuell kein Stream/Kino in '+d.region+' gefunden')));box.append(l);
    const u=safeUrl(d.link);if(u)box.append(link(null,'Details bei TMDB / JustWatch',u));
    if(csrf&&i.id){const a=el('a','abtn p','Übernehmen (Notiz, Poster, Infos)');a.href='#';a.addEventListener('click',async e=>{e.preventDefault();a.textContent='...';try{await adopt(i,d,txt);a.textContent='✓ Übernommen';setTimeout(go,900)}catch(x){a.textContent=x.message}});box.append(a)}
  }catch(e){box.replaceChildren(el('small',null,e.message))}}
function tvVariants(t){const m=t.match(/^(.*?)[ ]*[(]([^)]+)[)][ ]*$/);const v=[t];if(m){if(m[1].length>=2)v.push(m[1]);if(m[2].length>=2)v.push(m[2])}return [...new Set(v)].slice(0,3)}
async function tvCheck(i,box){box.hidden=false;
  if(!cfg.epg){box.replaceChildren(el('small',null,'EPG ist nicht konfiguriert (EPG_URL fehlt).'));return}
  box.replaceChildren(el('small',null,'Suche im TV-Programm...'));
  try{const seen=new Set(),res=[];
    for(const v of tvVariants(i.title)){const d=await jget('/api/epg/search?q='+encodeURIComponent(v));for(const r of d.results){const k=r.channel+'|'+r.start;if(!seen.has(k)){seen.add(k);res.push(r)}}}
    res.sort((a,b)=>a.start-b.start);box.replaceChildren();
    if(!res.length){box.append(el('small',null,'Aktuell nicht im TV-Programm (nächste 7 Tage).'));return}
    for(const r of res.slice(0,6)){const d=el('div');d.append(el('b',null,fmt(r.start)+': '),document.createTextNode(r.title+' · '+r.channel+(r.start*1000<=Date.now()?' (läuft jetzt)':'')));box.append(d)}
    if(res.length>6)box.append(el('small',null,'+ '+(res.length-6)+' weitere Termine'))
  }catch(e){box.replaceChildren(el('small',null,e.message))}}
async function syncAll(btn){if(!confirm('Alle Einträge mit TMDB abgleichen? Notiz, Poster und Infos werden ergänzt (ca. 2 Sekunden pro Titel).'))return;btn.disabled=true;let n=0,ok=0;
  for(const i of items.slice()){n++;btn.textContent='Abgleich '+n+'/'+items.length+'...';
    try{const d=await jget('/api/tmdb/where?'+qsFor(i));if(d.found&&!(i.year&&d.year&&i.year!==d.year)){await adopt(i,d,whereText(d));ok++}}catch(e){if(/Zu viele|nicht konfiguriert/.test(e.message)){if(/nicht konfiguriert/.test(e.message)){alert(e.message);break}await sleep(30000)}}
    await sleep(1600)}
  btn.disabled=false;btn.textContent='Alle mit TMDB abgleichen ('+ok+' von '+items.length+' aktualisiert)';stats();go()}
async function add(i,a){a.textContent='...';try{const j=await api('POST','/api/admin/items',{type:i.type,tmdbId:i.tmdbId,status:'want'});items.unshift(j.item);a.textContent='✓ Gemerkt';stats()}catch(e){a.textContent=e.message}}
function editor(i){const box=$('editor');box.replaceChildren();box.hidden=false;
  const f=el('form','glass panel2');f.append(el('h2',null,i?'Eintrag bearbeiten':'Neuer Eintrag'));
  const fld=(label,node)=>{const l=el('label','fld');l.append(el('span',null,label),node);f.append(l);return node};
  const t=fld('Titel',el('input'));t.required=true;t.maxLength=120;t.value=i?i.title:'';
  const ty=fld('Typ',el('select'));for(const [k,l] of Object.entries(TY)){const o=el('option',null,l);o.value=k;ty.append(o)}ty.value=i?i.type:'movie';
  const y=fld('Jahr',el('input'));y.maxLength=4;y.value=(i&&i.year)||'';
  const s=fld('Status',el('select'));for(const [k,l] of Object.entries(ST)){const o=el('option',null,l);o.value=k;s.append(o)}s.value=i?i.status:'want';
  const p=fld('Poster (https-Link oder TMDB-Pfad wie /abc.jpg)',el('input'));p.maxLength=300;p.value=(i&&i.poster)||'';
  const o=fld('Beschreibung',el('textarea'));o.maxLength=600;o.rows=3;o.value=(i&&i.overview)||'';
  const n=fld('Notiz (z.B. wo es laeuft)',el('input'));n.maxLength=200;n.value=(i&&i.note)||'';
  const msg=el('p','msg');const row=el('div','btns');
  const ok=el('button','abtn p','Speichern');ok.type='submit';const no=el('button','abtn','Abbrechen');no.type='button';
  const close=()=>{box.hidden=true;box.replaceChildren()};no.addEventListener('click',close);
  row.append(ok,no);f.append(msg,row);box.append(f);
  f.addEventListener('submit',async e=>{e.preventDefault();const body={type:ty.value,title:t.value,year:y.value,status:s.value,poster:p.value,overview:o.value,note:n.value};
    try{if(i){await api('PUT','/api/admin/items/'+encodeURIComponent(i.id),body);Object.assign(i,body)}else{const j=await api('POST','/api/admin/items',body);items.unshift(j.item)}close();stats();go()}catch(x){msg.textContent=x.message}});
  f.scrollIntoView({behavior:'smooth'});t.focus()}
function card(i,n,fromSearch){
  const c=el('article','card mcard glass');c.style.setProperty('--i',String(Math.min(n,12)));
  const im=mkImg(i,i.poster);
  if(im)c.append(im);else{const ph=el('div','ph','🎬');c.append(ph);if(!fromSearch)queuePoster(i,path=>{const x=mkImg(i,path);if(x&&ph.isConnected)ph.replaceWith(x)})}
  const b=el('div','b');b.append(el('h2',null,i.title+(i.year?' ('+i.year+')':'')));
  const meta=el('div','meta');meta.append(el('span','pill',TY[i.type]||i.type));
  if(i.status&&ST[i.status])meta.append(el('span','pill st',ST[i.status]));
  if(i.rating)meta.append(el('span','pill','★ '+i.rating));
  for(const g of (i.genres||[]).slice(0,2))meta.append(el('span','pill',g));
  b.append(meta,el('p',null,(i.overview||'').slice(0,160)));
  if(i.note&&!fromSearch)b.append(el('p',null,'📝 '+i.note));
  const prov=el('div','prov');prov.hidden=true;const tv=el('div','prov');tv.hidden=true;const bt=el('div','btns');
  const w=el('a',null,'🔎 Wo läuft es?');w.href='#';w.addEventListener('click',e=>{e.preventDefault();where(i,prov)});bt.append(w);
  const ep=el('a',null,'📺 Läuft im TV?');ep.href='#';ep.addEventListener('click',e=>{e.preventDefault();tvCheck(i,tv)});bt.append(ep);
  if(fromSearch&&csrf&&!items.some(x=>x.tmdbId===i.tmdbId&&x.type===i.type)){const a=el('a','p','+ Merken');a.href='#';a.addEventListener('click',e=>{e.preventDefault();add(i,a)});bt.append(a)}
  if(csrf&&!fromSearch){const ed=el('a',null,'✎ Bearbeiten');ed.href='#';ed.addEventListener('click',e=>{e.preventDefault();editor(i)});
    const de=el('a','d','🗑 Löschen');de.href='#';de.addEventListener('click',async e=>{e.preventDefault();if(!confirm('Wirklich löschen: '+i.title+'?'))return;try{await api('DELETE','/api/admin/items/'+encodeURIComponent(i.id));items=items.filter(x=>x.id!==i.id);stats();go()}catch(x){alert(x.message)}});bt.append(ed,de)}
  b.append(prov,tv,bt);c.append(b);return c}
function renderColl(){const s=q.value.toLowerCase().trim();grid.replaceChildren();grid.className='grid posters';
  const list=items.filter(i=>(!status||i.status===status)&&(!type||i.type===type)&&[i.title,i.overview,(i.genres||[]).join(' '),i.year,i.note].join(' ').toLowerCase().includes(s));
  empty.textContent='Nichts gefunden.';empty.hidden=list.length>0;list.forEach((i,n)=>grid.append(card(i,n,false)))}
async function remote(){const s=q.value.trim();grid.className=mode==='epg'?'list':'grid posters';
  if(mode==='tmdb'){if(!cfg.tmdb)return note('TMDB ist nicht konfiguriert (TMDB_API_KEY fehlt).');if(s.length<2)return note('Titel eingeben...');
    try{const d=await jget('/api/tmdb/search?q='+encodeURIComponent(s)+(type?'&type='+type:''));if(q.value.trim()!==s)return;grid.replaceChildren();empty.hidden=d.results.length>0;empty.textContent='Keine Treffer.';d.results.forEach((r,n)=>grid.append(card(r,n,true)))}catch(e){note(e.message)}return}
  if(!cfg.epg)return note('EPG ist nicht konfiguriert (EPG_URL fehlt).');if(s.length<2)return note('Titel oder Sendung eingeben...');
  try{const d=await jget('/api/epg/search?q='+encodeURIComponent(s));if(q.value.trim()!==s)return;grid.replaceChildren();empty.hidden=d.results.length>0;empty.textContent='Nichts im Programm gefunden.';
    for(const r of d.results){const row=el('article','row glass');const t=el('div','rt');t.append(el('b',null,r.title),el('span','pill',r.channel));row.append(t,el('small',null,fmt(r.start)+' - '+fmt(r.stop)+(r.start*1000<=Date.now()?'  (laeuft jetzt)':'')));if(r.desc)row.append(el('p',null,r.desc));grid.append(row)}}catch(e){note(e.message)}}
function go(){clearTimeout(timer);if(mode==='coll'){renderColl();return}timer=setTimeout(remote,350)}
q.addEventListener('input',go);
renderChips();stats();setMode('coll');
})();
