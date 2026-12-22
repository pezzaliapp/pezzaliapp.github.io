(function(){
  function toast(t){var d=document.createElement('div');d.className='toast';d.textContent=t;document.body.appendChild(d);setTimeout(function(){d.remove()},1800)}
  function copy(t){(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){toast('Copiato')},function(){prompt('Copia:',t)})}
  var sc=document.querySelector('.scene .x');if(sc)sc.onclick=function(){var c=sc.closest('.scene').classList.toggle('closed');sc.textContent=c?'Mostra':'Nascondi';sc.setAttribute('aria-expanded',!c)};
  document.querySelectorAll('[data-cite]').forEach(function(b){b.onclick=function(){copy(b.dataset.cite+' '+location.href.split('#')[0])}});
  var url=encodeURIComponent(location.href.split('#')[0]),ttl=encodeURIComponent(document.title);
  document.querySelectorAll('[data-share]').forEach(function(a){var k=a.dataset.share;
    if(k==='linkedin')a.href='https://www.linkedin.com/sharing/share-offsite/?url='+url;
    if(k==='x')a.href='https://x.com/intent/post?url='+url+'&text='+ttl;
    if(k==='bsky')a.href='https://bsky.app/intent/compose?text='+ttl+'%20'+url;
    if(k==='link')a.onclick=function(){copy(location.href.split('#')[0])}; else {a.target='_blank';a.rel='noopener'}});
  var KEY='agenti-salvati',saved=[];try{saved=JSON.parse(localStorage.getItem(KEY)||'[]')}catch(e){}
  document.querySelectorAll('[data-save]').forEach(function(b){var s=b.dataset.save;function paint(){var on=saved.indexOf(s)>=0;b.classList.toggle('on',on);b.firstElementChild.textContent=on?'Salvata ✓':'Salva'}paint();
    b.onclick=function(){var i=saved.indexOf(s);if(i>=0)saved.splice(i,1);else saved.push(s);try{localStorage.setItem(KEY,JSON.stringify(saved))}catch(e){}paint()}});
  var links=[].slice.call(document.querySelectorAll('.toc li a'));if(links.length&&'IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){links.forEach(function(l){l.classList.toggle('on',l.getAttribute('href')==='#'+e.target.id)})}})},{rootMargin:'-20% 0px -70% 0px'});
    links.forEach(function(l){var t=document.getElementById(l.getAttribute('href').slice(1));if(t)io.observe(t)})}
  var S=document.getElementById('search'),Q=document.getElementById('q'),R=document.getElementById('res');
  function norm(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')}
  function run(){var q=norm(Q.value.trim());R.innerHTML='';if(!q)return;(window.INDEX||[]).filter(function(x){return norm(x.t+' '+x.p).indexOf(q)>=0}).slice(0,30).forEach(function(x){var li=document.createElement('li');li.innerHTML='<a><small></small><span></span></a>';li.firstChild.href=x.u;li.querySelector('small').textContent=x.p;li.querySelector('span').textContent=x.t;R.appendChild(li)})}
  document.getElementById('openSearch').onclick=function(){S.hidden=false;Q.focus()};document.getElementById('closeSearch').onclick=function(){S.hidden=true};
  S.onclick=function(e){if(e.target===S)S.hidden=true};Q.oninput=run;document.addEventListener('keydown',function(e){if(e.key==='Escape')S.hidden=true;if(e.key==='/'&&S.hidden&&document.activeElement.tagName!=='INPUT'){e.preventDefault();S.hidden=false;Q.focus()}});
})();
