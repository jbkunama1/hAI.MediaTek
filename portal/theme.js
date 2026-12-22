window.SG=(()=>{
  const HEX=/^#[0-9a-f]{6}$/i,NAME=/^[A-Za-z0-9][A-Za-z0-9 _-]{0,39}$/,FURL=/^\/fonts\/[A-Za-z0-9%_.-]+\.woff2$/;
  const KEYS=['base','b1','b2','b3','fg','mut','ac','ink'];
  const FD='"SGDisplay","Orbitron","Rajdhani","Audiowide",ui-rounded,"Trebuchet MS",system-ui,sans-serif';
  const FB='"SGBody","Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
  function applyTheme(el,t){
    if(!t)return;
    if(t.id&&el===document.documentElement)el.dataset.theme=t.id;
    for(const k of KEYS)if(HEX.test(t[k]))el.style.setProperty('--'+k,t[k]);
    const a=Math.min(.8,Math.max(.03,Number(t.glassAlpha)||.07));
    el.style.setProperty('--glass','rgba(255,255,255,'+a+')');
    if(HEX.test(t.fg))el.style.setProperty('--bd','color-mix(in srgb,'+t.fg+' 18%,transparent)');
    if(el===document.documentElement&&HEX.test(t.base)){const m=document.querySelector('meta[name=theme-color]');if(m)m.setAttribute('content',t.base)}
  }
  function fontVar(name,def){return name&&NAME.test(name)?'"'+name+'",'+def:def}
  function applySettings(root,s){
    root.style.setProperty('--fd',fontVar(s.fontDisplay,FD));
    root.style.setProperty('--fb',fontVar(s.fontBody,FB));
    const r=parseInt(s.radius,10);
    if(r>=4&&r<=32)root.style.setProperty('--r',r+'px');
    root.classList.toggle('noanim',s.animations===false);
  }
  async function loadFonts(list){
    if(!window.FontFace)return;
    for(const f of list||[]){
      if(!f||!NAME.test(f.name)||!FURL.test(f.url))continue;
      try{const ff=new FontFace(f.name,'url("'+f.url+'")');await ff.load();document.fonts.add(ff)}catch(e){}
    }
  }
  function swatch(t){return 'linear-gradient(135deg,'+(HEX.test(t.b1)?t.b1:'#19c2c9')+','+(HEX.test(t.b2)?t.b2:'#2563eb')+')'}
  return{HEX,NAME,KEYS,applyTheme,applySettings,loadFonts,swatch};
})();
