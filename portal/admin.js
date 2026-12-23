(async()=>{
const $=id=>document.getElementById(id);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e};
const ST={want:'Will ich sehen',watching:'Schaue ich',seen:'Gesehen'};
let csrf='',items=[],S={},themes=[],E={};
const api=async(m,u,b)=>{const o={method:m,headers:{},cache:'no-store'};if(csrf&&m!=='GET')o.headers['X-CSRF-Token']=csrf;if(b!==undefined){o.headers['Content-Type']='application/json';o.body=JSON.stringify(b)}const r=await fetch(u,o);const j=await r.json().catch(()=>({}));if(!r.ok)throw Object.assign(new Error(j.error||('Fehler '+r.status)),{code:r.status});return j};
try{const p=await api('GET','/api/public');SG.applySettings(document.documentElement,p.settings);SG.applyTheme(document.documentElement,p.themes.find(x=>x.id===p.settings.defaultTheme)||p.themes[0])}catch(e){}
function render(){$('cnt').textContent=String(items.length);const box=$('list');box.replaceChildren();
  for(const i of items){const r=el('div','irow');r.append(el('b',null,i.title+(i.year?' ('+i.year+')':'')+' - '+(i.type==='tv'?'Serie':'Film')));
    const sel=el('select');for(const [k,l] of Object.entries(ST)){const o=el('option',null,l);o.value=k;if(k===i.status)o.selected=true;sel.append(o)}
    const note=el('input');note.value=i.note||'';note.placeholder='Notiz';note.maxLength=200;
    const save=el('button','abtn','Speichern');save.type='button';
    save.addEventListener('click',async()=>{try{await api('PUT','/api/admin/items/'+encodeURIComponent(i.id),{status:sel.value,note:note.value});i.status=sel.value;i.note=note.value;save.textContent='✓'}catch(e){save.textContent=e.message}});
    const del=el('button','abtn d','Loeschen');del.type='button';
    del.addEventListener('click',async()=>{if(!confirm('Wirklich loeschen: '+i.title+'?'))return;try{await api('DELETE','/api/admin/items/'+encodeURIComponent(i.id));items=items.filter(x=>x.id!==i.id);render()}catch(e){del.textContent=e.message}});
    r.append(sel,note,save,del);box.append(r)}}
function fillSettings(){$('st').value=S.siteTitle||'';$('sl').value=S.lead||'';const s=$('sth');s.replaceChildren();for(const t of themes){const o=el('option',null,t.label);o.value=t.id;if(t.id===S.defaultTheme)o.selected=true;s.append(o)}}
function fillEpg(){$('een').checked=S.epgEnabled!==false;$('eurl').value=S.epgUrl||'';const e=E||{};
  $('est').textContent=(S.epgEnabled===false?'EPG ist ausgeschaltet. ':'')+(e.loaded?'Zuletzt geladen: '+new Date(e.loaded*1000).toLocaleString('de-DE')+' ('+e.count+' Sendungen). ':'Noch nicht geladen. ')+(e.error?'Letzter Fehler: '+e.error+'. ':'')+(!S.epgUrl&&e.envUrl?'Es wird der Link aus der Stack-Variable EPG_URL genutzt.':'')}
async function refreshEpg(){try{const d=await api('GET','/api/admin/state');S=d.settings;E=d.epg||{};fillEpg()}catch(e){}}
async function load(){const d=await api('GET','/api/admin/state');csrf=d.csrf;items=d.items;S=d.settings;themes=d.themes;E=d.epg||{};$('login').hidden=true;$('app').hidden=false;$('logout').hidden=false;render();fillSettings();fillEpg()}
$('lf').addEventListener('submit',async e=>{e.preventDefault();try{const j=await api('POST','/api/admin/login',{password:$('pw').value});csrf=j.csrf;await load()}catch(x){$('lmsg').textContent=x.message}});
$('logout').addEventListener('click',async()=>{try{await api('POST','/api/admin/logout',{})}catch(e){}location.reload()});
$('tf').addEventListener('submit',async e=>{e.preventDefault();$('tmsg').textContent='Suche...';const box=$('tres');box.replaceChildren();
  try{const d=await api('GET','/api/tmdb/search?q='+encodeURIComponent($('tq').value.trim()));$('tmsg').textContent=d.results.length?'':'Keine Treffer.';
    for(const r of d.results){const row=el('div','irow');row.append(el('b',null,r.title+(r.year?' ('+r.year+')':'')+' - '+(r.type==='tv'?'Serie':'Film')));const a=el('button','abtn p','+ Merken');a.type='button';
      a.addEventListener('click',async()=>{try{const j=await api('POST','/api/admin/items',{type:r.type,tmdbId:r.tmdbId,status:'want'});items.unshift(j.item);render();a.textContent='✓'}catch(x){a.textContent=x.message}});row.append(a);box.append(row)}}catch(x){$('tmsg').textContent=x.message}});
$('mf').addEventListener('submit',async e=>{e.preventDefault();try{const j=await api('POST','/api/admin/items',{type:$('mty').value,title:$('mt').value,year:$('my').value,status:'want'});items.unshift(j.item);render();$('mf').reset()}catch(x){alert(x.message)}});
$('sf').addEventListener('submit',async e=>{e.preventDefault();try{const j=await api('PUT','/api/admin/settings',{siteTitle:$('st').value,lead:$('sl').value,defaultTheme:$('sth').value});S=j.settings;$('smsg').textContent='Gespeichert.'}catch(x){$('smsg').textContent=x.message}});
$('ef').addEventListener('submit',async e=>{e.preventDefault();try{const j=await api('PUT','/api/admin/settings',{epgEnabled:$('een').checked,epgUrl:$('eurl').value.trim()});S=j.settings;$('emsg').textContent='Gespeichert. Das EPG wird neu geladen.';setTimeout(refreshEpg,4000)}catch(x){$('emsg').textContent=x.message}});
$('erf').addEventListener('click',async()=>{try{await api('POST','/api/admin/epg/refresh',{});$('emsg').textContent='Neuladen angefordert.';setTimeout(refreshEpg,5000)}catch(x){$('emsg').textContent=x.message}});
$('imp').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;try{const data=JSON.parse(await f.text());const j=await api('POST','/api/admin/import',{mode:'merge',data});$('bmsg').textContent='Import ok: '+j.items+' Titel';await load()}catch(x){$('bmsg').textContent=x.message}});
try{await load()}catch(e){if(e.code===503)$('lmsg').textContent=e.message}
})();
