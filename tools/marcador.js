(async function(){
  var TEAM=1271;
  function grab(scripts){
    for(var s of scripts){
      var t=s.textContent||'';if(t.indexOf('summaries')<0)continue;
      var m=t.match(/^\s*self\.__next_f\.push\((\[[\s\S]*\])\)\s*;?\s*$/);if(!m)continue;
      var d;try{d=String(JSON.parse(m[1])[1])}catch(e){continue}
      var i=d.indexOf('"details":{"summaries"');if(i<0)continue;
      var dep=0,k=i;for(;k>=0;k--){var c=d[k];if(c==='}')dep++;else if(c==='{'){if(dep===0)break;dep--}}
      var dp=0,inS=false,e=k;for(;e<d.length;e++){var c2=d[e];if(inS){if(c2==='\\'){e++;continue}if(c2==='"')inS=false;continue}if(c2==='"')inS=true;else if(c2==='{')dp++;else if(c2==='}'){dp--;if(dp===0)break}}
      try{var o=JSON.parse(d.slice(k,e+1));if(o.match&&o.details)return o}catch(e){}
    }
    return null;
  }
  function box(html){
    var old=document.getElementById('nvkBox');if(old)old.remove();
    var b=document.createElement('div');b.id='nvkBox';
    b.style.cssText='position:fixed;z-index:2147483647;left:50%;top:20px;transform:translateX(-50%);width:min(520px,94vw);background:#1B1514;color:#FBF8F6;border:2px solid #D7262D;border-radius:16px;padding:16px 18px;font:15px/1.45 system-ui,sans-serif;box-shadow:0 20px 50px rgba(0,0,0,.6)';
    b.innerHTML=html+'<button id="nvkX" style="margin-top:12px;background:#D7262D;color:#fff;border:0;border-radius:99px;padding:8px 16px;font-weight:700;cursor:pointer">Cerrar</button>';
    document.body.appendChild(b);document.getElementById('nvkX').onclick=function(){b.remove()};
  }
  if(!/\/match\/-?\d+/.test(location.pathname)){box('<b>Novaskil FC</b><p>Abre primero la página del partido en EA FC Stats (una dirección del tipo eafcstats.es/match/...) y vuelve a pulsar el marcador.</p>');return}
  var R=grab(document.scripts);
  if(!R){try{var html=await (await fetch(location.href,{credentials:'include'})).text();R=grab(new DOMParser().parseFromString(html,'text/html').scripts)}catch(e){}}
  if(!R){box('<b>Novaskil FC</b><p>No he encontrado los datos del partido en esta página. Recárgala y vuelve a pulsar el marcador.</p>');return}
  var M=R.match,P=R.details.players||[],S=R.details.summaries||{};
  var home=M.home_team&&M.home_team.id===TEAM,away=M.away_team&&M.away_team.id===TEAM;
  if(!home&&!away){box('<b>Novaskil FC</b><p>Este partido no es de Novaskil FC.</p>');return}
  var rv=home?M.away_team:M.home_team;
  var when=new Date(M.scheduled_at||(M.match_date+'T'+M.match_time+'Z'));
  var p2=function(n){return String(n).padStart(2,'0')};
  var loc=new Intl.DateTimeFormat('es-ES',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(when).reduce(function(a,x){a[x.type]=x.value;return a},{});
  var LN={goalkeeper:'g',defender:'d',midfielder:'m',forward:'f'};
  function pl(x){return[x.playername,LN[x.position]||x.position||'',x.goals||0,x.assists||0,x.rating==null?null:x.rating,x.mom?1:0,Math.round((x.secondsplayed||0)/60)]}
  function st(id){var s=S[id]||{};return[s.shots||0,s.passes||0,s.tacklesmade||0,s.saves||0,s.redcards||0]}
  var D={v:1,src:location.href.split('?')[0],eid:M.id,cid:M.competition_id,comp:M.competition,date:loc.year+'-'+loc.month+'-'+loc.day,time:p2(loc.hour==='24'?'00':loc.hour)+':'+loc.minute,home:home,rival:rv.name,rid:rv.id,
    gf:home?M.home_goals:M.away_goals,ga:home?M.away_goals:M.home_goals,
    nv:P.filter(function(x){return x.team_id===TEAM}).map(pl),rv:P.filter(function(x){return x.team_id!==TEAM}).map(pl),sn:st(TEAM),sr:st(rv.id)};
  var txt='NOVASKIL-PARTIDO '+JSON.stringify(D);
  var ok=false;try{await navigator.clipboard.writeText(txt);ok=true}catch(e){}
  if(!ok){try{var ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();ok=document.execCommand('copy');ta.remove()}catch(e){}}
  var mvp=D.nv.filter(function(x){return x[5]})[0];
  var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  box('<b style="font-size:17px">'+(ok?'✅ Partido copiado':'Copia este texto')+'</b>'+
    '<p style="margin:8px 0">'+esc(D.comp)+' · '+D.date+' '+D.time+'<br><b>'+(home?'Novaskil FC '+D.gf+' - '+D.ga+' '+esc(D.rival):esc(D.rival)+' '+D.ga+' - '+D.gf+' Novaskil FC')+'</b><br>'+(D.nv.length?D.nv.length+' jugadores de Novaskil':'EA FC Stats no tiene alineación de este partido')+(mvp?' · MVP: '+esc(mvp[0]):'')+'</p>'+
    (ok?'<p style="margin:0;color:#E8DAD6">Pégalo en el chat con Claude (Ctrl+V) y lo añadirá a la web.</p>':'<textarea readonly style="width:100%;height:90px;margin-top:6px;font:12px monospace">'+esc(txt)+'</textarea><p style="margin:6px 0 0;color:#E8DAD6">Selecciónalo todo, cópialo y pégalo en el chat con Claude.</p>'));
})();
