/* MADHOUSE GA4: opt-in, canonical homepage only. */
(function setup(w,d){
  'use strict';
  const id='G-Y1NKE906L3', key='jdj-analytics-consent-v1';
  if(w.location.protocol!=='https:' || w.location.hostname!=='johnnydajoker.com' || !['/','/index.html'].includes(w.location.pathname) || w.location.search || w.top!==w.self) return;
  const panel=d.getElementById('analytics-consent'), settings=d.getElementById('analytics-settings'), status=d.getElementById('analytics-status');
  if(!panel||!settings||!status) return;
  let started=false, choice=null;
  try { choice=w.localStorage.getItem(key); } catch {}
  function clearCookies(){
    for(const item of d.cookie.split(';')){
      const name=item.split('=')[0].trim();
      if(!/^_ga(?:_|$)/.test(name))continue;
      for(const domain of ['', '; Domain=johnnydajoker.com', '; Domain=.johnnydajoker.com']){
        d.cookie=name+'=; Max-Age=0; Path=/; Secure; SameSite=Lax'+domain;
      }
    }
  }
  function start(){
    if(started||choice!=='granted'||w.navigator.globalPrivacyControl===true)return;
    started=true;
    w['ga-disable-'+id]=false;
    w.dataLayer=w.dataLayer||[];
    w.gtag=function(){w.dataLayer.push(arguments);};
    w.gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    w.gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    w.gtag('js',new Date());
    let ref='';
    try{const u=new w.URL(d.referrer);if(['http:','https:'].includes(u.protocol))ref=u.origin+'/';}catch{}
    w.gtag('config',id,{allow_google_signals:false,allow_ad_personalization_signals:false,page_location:w.location.origin+w.location.pathname,page_referrer:ref});
    const tag=d.createElement('script');tag.async=true;tag.src='https://www.googletagmanager.com/gtag/js?id='+id;tag.id='madhouse-ga4';d.head.appendChild(tag);
  }
  function show(){panel.hidden=false;status.textContent=choice==='granted'?'Optional Google Analytics is allowed.':choice==='denied'?'Optional Google Analytics is off.':'Choose whether to allow optional Google Analytics.';}
  function select(value){
    if(value==='granted'&&w.navigator.globalPrivacyControl===true){status.textContent='Your browser privacy signal keeps optional Google Analytics off.';return;}
    if(value==='denied'){w['ga-disable-'+id]=true;clearCookies();}
    try{w.localStorage.setItem(key,value);}catch{
      if(value==='denied'){choice='denied';try{w.localStorage.removeItem(key);}catch{}}
      status.textContent='Your browser could not save this preference. Optional analytics will not be enabled by this action.';return;
    }
    choice=value;panel.hidden=true;
    if(value==='granted')start();else if(started)w.location.reload();
  }
  settings.hidden=false;
  settings.addEventListener('click',show);
  d.getElementById('analytics-allow').addEventListener('click',()=>select('granted'));
  d.getElementById('analytics-decline').addEventListener('click',()=>select('denied'));
  w.addEventListener('storage',e=>{if(e.key===key&&e.newValue!=='granted'){w['ga-disable-'+id]=true;clearCookies();w.location.reload();}});
  w.madhouseTrack=(name,p={})=>{
    if(!started||choice!=='granted'||w['ga-disable-'+id]||w.navigator.globalPrivacyControl===true)return;
    let safe;
    const catalog=Array.isArray(w.VAULT_CATALOG)?w.VAULT_CATALOG:[];
    if(name==='vault_game_launch'||name==='vault_favourite_toggle'){
      const g=catalog.find(g=>g.title===p.game_name);
      if(!g)return;
      if(name==='vault_game_launch')safe={game_name:g.title,game_category:g.category,game_status:g.status};
      else if(['add','remove'].includes(p.action))safe={game_name:g.title,action:p.action};
    }else if(name==='vault_category_select'&&(['All',...catalog.map(g=>g.category)].includes(p.category_name)))safe={category_name:p.category_name};
    else if(name==='vault_collection_select'&&['Racing','classic','Shooter','Survival','verified'].includes(p.collection_name))safe={collection_name:p.collection_name};
    else if(name==='vault_intro_skip'&&p.method==='skip_button')safe={method:'skip_button'};
    if(safe)w.gtag('event',name,safe);
  };
  // Capture public launch clicks before UI handlers can redraw the link.
  // Resolve the URL against the public catalogue; never send raw clicked URLs,
  // local imports, resources, broken entries or Test Lab destinations.
  const launchSelector='a.launch, a.vault-rail-item, #featuredlink, #daily-play, #roulette-play, .carbon-feature a, .pick-card a, a.new-drop-card, a.mini-game';
  function normalUrl(value){
    try{const u=new w.URL(value);return u.protocol==='https:'?u.href:null;}catch{return null;}
  }
  d.addEventListener('click',e=>{
    const a=e.target?.closest?.(launchSelector);
    if(!a||a.hidden||a.closest('#vault-testlab, .vault-importer'))return;
    const href=normalUrl(a.href);
    if(!href)return;
    const catalog=Array.isArray(w.VAULT_CATALOG)?w.VAULT_CATALOG:[];
    const g=catalog.find(g=>g.type==='GAME'&&g.status!=='broken'&&normalUrl(g.url)===href);
    if(g)w.madhouseTrack('vault_game_launch',{game_name:g.title});
  },true);
  if(choice==='granted'&&w.navigator.globalPrivacyControl!==true)start();
  else if(choice!=='denied'&&w.navigator.globalPrivacyControl!==true)show();
  if(w.location.hash==='#analytics-preferences')show();
})(window, document);
