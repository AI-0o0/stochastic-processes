#!/usr/bin/env python3
import json, os, re, html
W = os.path.expanduser('~/workspace')
secs = json.load(open(os.path.join(W, 'stochastic-site/sections.json')))
for s in secs:
    s['body'] = s['body'].replace('(Habiba version) ', '').replace('(Prince version) ', '')
    s['intro'] = s['intro'].replace('(Habiba version) ', '').replace('(Prince version) ', '')

total_prob = sum(s['n_prob'] for s in secs)
ACCENTS = ['#E8622A', '#1E3468', '#e8322b', '#0E7C6B']

cards = []
for idx, s in enumerate(secs):
    c = ACCENTS[idx % len(ACCENTS)]
    meta = f"{s['n_prob']} مسألة محلولة" if s['n_prob'] else f"{s['n_sol']} براهين مشروحة"
    if s['id'] == 'sheet': meta = '90 مسألة من المحاضرات، محلولة بالكامل'
    if s['id'] == 'bank': meta = '80 سؤال جديد + 3 امتحانات تجريبية'
    cards.append(f'''<a class="lec-card" href="#/{s['id']}" style="--c:{c}" data-search="{html.escape(s['ar'] + ' ' + s['en'])}">
      <span class="lec-sym" dir="ltr"><span class="sym">{s['symbol']}</span><span class="badge">{s['badge']}</span></span>
      <span class="lec-ar">{s['ar']}</span>
      <span class="lec-en" dir="ltr">{html.escape(s['en'])}</span>
      <span class="lec-meta">{meta}</span>
    </a>''')

views = []
for idx, s in enumerate(secs):
    c = ACCENTS[idx % len(ACCENTS)]
    toc = ''.join(f'<a class="chip" href="#/{s["id"]}/{sid}" dir="ltr">{html.escape(re.sub("<[^>]+>","",t))}</a>' for sid, t in s['secs'])
    prev = secs[idx-1] if idx > 0 else None
    nxt = secs[idx+1] if idx < len(secs)-1 else None
    nav = '<nav class="prevnext">'
    nav += f'<a class="pn" href="#/{prev["id"]}"><small>السابق</small><b>{prev["ar"]}</b></a>' if prev else '<span></span>'
    nav += f'<a class="pn next" href="#/{nxt["id"]}"><small>التالي</small><b>{nxt["ar"]}</b></a>' if nxt else '<span></span>'
    nav += '</nav>'
    views.append(f'''<section class="view" id="view-{s['id']}" hidden style="--c:{c}">
  <a class="back" href="#/">→ كل المحاضرات</a>
  <div class="sec-head">
    <span class="badge big">{s['badge']}</span>
    <h1>{s['ar']}</h1>
    <p class="sec-en" dir="ltr">{html.escape(s['en'])}</p>
  </div>
  <div class="intro formula" dir="rtl">{s['intro']}</div>
  <div class="toolbar">
    <div class="chips">{toc}</div>
    <button class="toggle-sol" type="button">إظهار كل الحلول</button>
  </div>
  <div class="content">{s['body']}</div>
  {nav}
</section>''')

TEMPLATE = r'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stochastic Processes — العمليات العشوائية</title>
<meta name="description" content="شرح ومسائل محلولة في العمليات العشوائية: Markov Chains وHMM وCTMC، بالعربي مع شرح الحل.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Kufam:wght@500;700;800;900&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<style>
:root{--paper:#f2f0eb;--card:#fbfaf7;--ink:#141414;--muted:#6b6760;--line:#dcd7cd;--red:#e8322b;--indigo:#1E3468;--orange:#E8622A;--cyan:#7FD4FF;color-scheme:light}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{background:var(--paper);color:var(--ink);font-family:"IBM Plex Sans Arabic",system-ui,sans-serif;font-size:18px;line-height:1.8;overflow-x:hidden}
.wrap{max-width:860px;margin:0 auto;padding:0 18px 56px}
header{position:sticky;top:0;z-index:50;background:color-mix(in srgb,var(--paper) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.header-in{max-width:860px;margin:0 auto;padding:12px 18px;display:flex;align-items:center;gap:14px}
.brand{font-family:"Kufam",sans-serif;font-weight:900;font-size:20px;color:var(--ink);text-decoration:none;display:flex;align-items:center;gap:9px;min-height:40px}
.brand i{width:11px;height:11px;border-radius:50%;background:var(--red);flex:none}
.brand small{font-family:"Inter",sans-serif;font-weight:700;font-size:12px;color:var(--muted);letter-spacing:.04em}
.header-search{margin-inline-start:auto;flex:0 1 300px;position:relative}
.header-search input{width:100%;height:42px;border:1px solid var(--line);border-radius:14px;background:var(--card);padding:0 14px;font:inherit;font-size:16px;color:var(--ink)}
.header-search input:focus{outline:2px solid var(--orange);outline-offset:1px}
#results{position:absolute;top:48px;inset-inline:0;background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:0 18px 40px rgba(20,20,20,.16);overflow:hidden;max-height:60vh;overflow-y:auto}
#results a{display:block;padding:11px 14px;color:var(--ink);text-decoration:none;border-bottom:1px solid var(--line);font-size:15px;line-height:1.55}
#results a:last-child{border-bottom:0}
#results a:hover{background:var(--paper)}
#results b{font-family:"Kufam",sans-serif;font-size:14px;color:var(--orange)}
#results .none{padding:14px;color:var(--muted)}
h1{font-family:"Kufam",sans-serif;font-weight:900;font-size:clamp(38px,9vw,64px);line-height:1.35}
h1 .hl{background:var(--red);color:var(--ink);padding:0 14px 4px;border-radius:14px;display:inline-block}
.hero{padding-top:34px}
.lead{font-size:20px;margin-top:14px;max-width:640px}
.lead .en-term{font-weight:700}
.stats{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:10px 16px;font-weight:700;font-size:16px}
.stat b{font-family:"Kufam",sans-serif;font-size:22px;color:var(--orange)}
.box{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:20px 22px;margin-top:24px}
.box h2{font-family:"Kufam",sans-serif;font-weight:800;font-size:25px;line-height:1.4;margin-bottom:6px}
ul.dots{list-style:none}
ul.dots li{position:relative;padding:5px 22px 5px 0;font-size:17px}
ul.dots li::before{content:"";position:absolute;right:2px;top:17px;width:9px;height:9px;border-radius:50%;background:var(--red)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:26px}
@media(max-width:560px){.grid{grid-template-columns:1fr 1fr;gap:12px}}
.lec-card{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:20px;overflow:hidden;text-decoration:none;color:var(--ink);transition:transform .15s ease,border-color .15s ease}
.lec-card:hover{transform:translateY(-3px);border-color:var(--c)}
.lec-sym{position:relative;white-space:nowrap;display:grid;place-items:center;min-height:104px;background:var(--c);color:#FFFDF9;font-family:"Inter",sans-serif;font-weight:800;font-size:30px;padding:18px 12px;text-align:center}
.lec-sym sub,.lec-sym sup{font-size:.55em}
.badge{position:absolute;top:12px;inset-inline-end:12px;width:auto;min-width:44px;height:44px;padding:0 10px;white-space:nowrap;border-radius:50%;background:var(--orange);color:#fff;display:grid;place-items:center;font-family:"Kufam",sans-serif;font-weight:900;font-size:17px;border:3px solid var(--card)}
.badge.big{position:static;width:56px;height:56px;font-size:20px;border:0;flex:none}
.lec-ar{font-family:"Kufam",sans-serif;font-weight:800;font-size:20px;line-height:1.5;padding:14px 16px 0}
.lec-en{font-family:"Inter",sans-serif;font-size:13.5px;font-weight:600;color:var(--muted);line-height:1.5;padding:2px 16px 0;text-align:left}
.lec-meta{font-size:14.5px;color:var(--muted);padding:8px 16px 16px;margin-top:auto}
.back{display:inline-flex;align-items:center;min-height:44px;font-weight:700;color:var(--ink);text-decoration:none;margin-top:18px}
.sec-head{display:flex;align-items:flex-start;gap:16px;margin-top:6px;flex-wrap:wrap}
.sec-head h1{font-size:clamp(30px,7vw,48px);flex:1;min-width:240px;text-align:right}
.sec-en{font-family:"Inter",sans-serif;font-weight:700;color:var(--muted);font-size:17px;width:100%}
.intro{margin-top:20px}
.toolbar{display:flex;flex-direction:column;gap:10px;align-items:flex-start;margin:22px 0 4px}
.chips{display:flex;flex-wrap:wrap;gap:8px;flex:1}
.chip{font-family:"Inter",sans-serif;font-size:13.5px;font-weight:700;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:8px 14px;text-decoration:none;min-height:38px;display:inline-flex;align-items:center}
.toggle-sol{font-family:"Kufam",sans-serif;font-weight:800;font-size:16px;background:var(--ink);color:var(--paper);border:0;border-radius:14px;padding:11px 18px;min-height:46px;cursor:pointer}
.content{margin-top:10px}
.content p{margin:12px 0}
p.en,.en{font-family:"Inter",sans-serif;font-size:16.5px;line-height:1.75;text-align:left}
p.ar,.ar{font-size:18px;line-height:1.9}
.en-term{font-family:"Inter",sans-serif;font-weight:600;font-size:.92em;unicode-bidi:isolate}
h2.sec{font-family:"Kufam",sans-serif;font-weight:900;font-size:clamp(23px,5.5vw,32px);line-height:1.45;margin:38px 0 14px;display:flex;align-items:center;gap:11px;flex-wrap:wrap;scroll-margin-top:84px}
h2.sec .dot{width:11px;height:11px;border-radius:50%;background:var(--red);flex:none;align-self:center}
.sec-sub{font-family:"Inter",sans-serif;font-size:14px;font-weight:700;color:var(--muted)}
.formula{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--c,var(--indigo));border-radius:20px;padding:8px 20px 14px;margin:18px 0}
.formula .ar-block p:first-child{margin-top:10px}
.ar-block{margin:10px 0}
.prob{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:6px 20px 16px;margin:16px 0;scroll-margin-top:84px}
.prob.flash{outline:3px solid var(--orange);outline-offset:2px}
.prob-q{font-size:17px}
.prob-q b{font-family:"Kufam",sans-serif}
details.sol{margin-top:12px}
details.sol summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:8px;background:var(--red);color:#fff;font-family:"Kufam",sans-serif;font-weight:800;font-size:16.5px;border-radius:14px;padding:10px 20px;min-height:46px}
details.sol summary::-webkit-details-marker{display:none}
details.sol summary::after{content:"▾";font-size:14px}
details.sol[open] summary{background:var(--ink)}
details.sol[open] summary::after{content:"▴"}
.sol-body{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:6px 18px 12px;margin-top:12px}
.sharh{background:color-mix(in srgb,var(--orange) 9%,var(--card));border:1px solid color-mix(in srgb,var(--orange) 35%,var(--line));border-radius:14px;padding:4px 16px 8px;margin:14px 0 6px}
.sharh p{margin:8px 0}
.math{overflow-x:auto;overflow-y:hidden;padding:10px 2px;text-align:center;scrollbar-width:thin}
.katex{font-size:1.14em;direction:ltr;unicode-bidi:isolate}
.katex-display{margin:.4em 0}
.diagram{overflow-x:auto;padding:8px 0;text-align:center;scrollbar-width:thin}
.diagram svg{min-width:540px;max-width:760px;width:100%;height:auto}
.diagram .node-c{fill:#fff;stroke:var(--indigo);stroke-width:3}
.diagram .node-r{fill:color-mix(in srgb,var(--cyan) 22%,#fff);stroke:var(--indigo);stroke-width:2.6}
.diagram .edge{stroke:#8a8578;stroke-width:2.2;fill:none}
.diagram .arr-head{fill:#8a8578}
.diagram text{font-family:"Inter",sans-serif;text-anchor:middle;fill:var(--ink)}
.diagram .node-lab.big{font-size:25px;font-weight:800}
.diagram .node-lab.val{font-size:19px;font-weight:700;fill:var(--indigo)}
.diagram .node-lab.head{font-size:20px;font-weight:800;fill:var(--indigo)}
.diagram .edge-lab{font-size:18px;font-weight:700;fill:var(--muted)}
.diagram .sub{font-size:.68em;baseline-shift:sub}
.diagram .sup{font-size:.68em;baseline-shift:super}
.center{text-align:center}
.center p{text-align:center}
.tbl-wrap{overflow-x:auto;margin:14px 0}
.tbl{border-collapse:collapse;margin:0 auto;font-family:"Inter",sans-serif;font-size:15.5px;background:#fff}
.tbl td{border:1px solid var(--line);padding:8px 14px;text-align:center}
.prevnext{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:40px}
.pn{display:flex;flex-direction:column;gap:2px;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px 18px;text-decoration:none;color:var(--ink);min-height:44px}
.pn small{color:var(--muted);font-weight:700}
.pn b{font-family:"Kufam",sans-serif;font-size:18px;line-height:1.5}
.pn.next{text-align:left}
footer{margin-top:44px;padding-top:18px;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:var(--muted);font-size:15px}
@media(max-width:560px){
  body{font-size:17px}
  .brand small{display:none}
  .brand{font-size:17px;white-space:nowrap}
  .header-search{flex:1 1 auto}
  .katex{font-size:1.06em}
  #results{position:fixed;top:64px;inset-inline:12px}
  .lec-ar{font-size:17px;padding:12px 13px 0}
  .lec-en{padding:2px 13px 0;font-size:12.5px}
  .lec-meta{padding:6px 13px 13px;font-size:13.5px}
  .lec-sym{min-height:88px;font-size:24px}
  .badge{width:auto;min-width:38px;height:38px;font-size:15px}
  .prob,.formula{padding-inline:15px}
  .sol-body{padding-inline:13px}
  .prevnext{grid-template-columns:1fr}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.lec-card{transition:none}}
</style>
</head>
<body>
<header><div class="header-in">
  <a class="brand" href="#/"><i></i>العمليات العشوائية <small>STOCHASTIC PROCESSES</small></a>
  <div class="header-search">
    <input id="search" type="search" placeholder="دوّر على مسألة…" aria-label="بحث">
    <div id="results" hidden></div>
  </div>
</div></header>
<main class="wrap">
<section class="view" id="view-home">
  <div class="hero">
    <h1>العمليات <span class="hl">العشوائية</span></h1>
    <p class="lead">شرح كل محاضرة بالعربي والمصطلحات بالإنجليزي، ومسائل بصيغة الامتحان محلولة خطوة خطوة، وبعد كل حل <b>شرح الحل</b> بالعربي. من <span class="en-term" dir="ltr">Markov Chains</span> إلى <span class="en-term" dir="ltr">HMM</span> و<span class="en-term" dir="ltr">CTMC</span>&#x200f;.</p>
    <div class="stats">
      <span class="stat"><b>11</b> محاضرة</span>
      <span class="stat"><b>__TOTAL__</b> مسألة محلولة</span>
      <span class="stat"><b>10</b> براهين مشروحة</span>
      <span class="stat"><b>3</b> امتحانات تجريبية</span>
    </div>
  </div>
  <div class="box">
    <h2>إزاي تذاكر من هنا؟</h2>
    <ul class="dots">
      <li>اقرأ شرح المحاضرة الأول، وركّز على الكروت اللي فيها القوانين الأساسية.</li>
      <li>حلّ كل مسألة على ورقة قبل ما تفتح «الحل وشرح الحل».</li>
      <li>بعد المحاضرات، جرّب شيت الأسئلة وبنك الأسئلة، ووقّت نفسك في الامتحانات التجريبية.</li>
    </ul>
  </div>
  <div class="grid">__CARDS__</div>
</section>
__VIEWS__
<footer><span>العمليات العشوائية — شرح ومسائل محلولة</span><span dir="ltr">Stochastic Processes · Final Revision</span></footer>
</main>
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<script>
var rendered = {};
function renderMath(el){
  if(!el || rendered[el.id] || typeof renderMathInElement !== 'function') return;
  rendered[el.id] = true;
  renderMathInElement(el, {delimiters:[{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false}], throwOnError:false, strict:false});
}
function route(){
  var hash = location.hash.replace(/^#\/?/, '');
  var parts = hash.split('/').filter(Boolean);
  var id = parts[0] || 'home';
  var view = document.getElementById('view-' + id) || document.getElementById('view-home');
  document.querySelectorAll('.view').forEach(function(v){ v.hidden = v !== view; });
  renderMath(view);
  if(parts[1]){
    var t = document.getElementById(parts[1]);
    if(t){ setTimeout(function(){ t.scrollIntoView({block:'start'}); }, 30); return; }
  }
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
route();

document.querySelectorAll('.toggle-sol').forEach(function(btn){
  btn.addEventListener('click', function(){
    var view = btn.closest('.view');
    var sols = view.querySelectorAll('details.sol');
    var openAll = ![].every.call(sols, function(d){ return d.open; });
    sols.forEach(function(d){ d.open = openAll; });
    btn.textContent = openAll ? 'إخفاء كل الحلول' : 'إظهار كل الحلول';
  });
});

/* search across all problems */
var index = [];
document.querySelectorAll('.view[id^="view-"]').forEach(function(view){
  if(view.id === 'view-home') return;
  var secId = view.id.replace('view-','');
  var secName = view.querySelector('.sec-head h1').textContent.trim();
  view.querySelectorAll('.prob').forEach(function(prob, i){
    prob.id = secId + '-p' + (i+1);
    var q = prob.querySelector('.prob-q');
    index.push({secId:secId, secName:secName, probId:prob.id,
      title:(q ? q.textContent.trim().slice(0,110) : ''),
      text:prob.textContent.toLowerCase()});
  });
});
var input = document.getElementById('search'), results = document.getElementById('results');
input.addEventListener('input', function(){
  var q = input.value.trim().toLowerCase();
  if(q.length < 2){ results.hidden = true; return; }
  var hits = index.filter(function(it){ return it.text.indexOf(q) !== -1; }).slice(0, 12);
  results.innerHTML = hits.length ? hits.map(function(h){
    return '<a href="#/' + h.secId + '/' + h.probId + '"><b>' + h.secName + '</b><br><span dir="ltr">' +
      h.title.replace(/</g,'&lt;') + '…</span></a>';
  }).join('') : '<div class="none">مفيش نتائج لـ «' + q.replace(/</g,'&lt;') + '»</div>';
  results.hidden = false;
});
results.addEventListener('click', function(e){
  var a = e.target.closest('a'); if(!a) return;
  results.hidden = true; input.value = '';
  var probId = a.getAttribute('href').split('/')[2];
  setTimeout(function(){
    var p = document.getElementById(probId);
    if(p){ p.classList.add('flash'); setTimeout(function(){ p.classList.remove('flash'); }, 2200); }
  }, 80);
});
document.addEventListener('click', function(e){
  if(!e.target.closest('.header-search')) results.hidden = true;
});
</script>
</body>
</html>
'''

out = TEMPLATE.replace('__CARDS__', '\n'.join(cards)).replace('__VIEWS__', '\n'.join(views)).replace('__TOTAL__', str(total_prob))
dest1 = os.path.join(W, 'ts-spaces/stochastic-processes/index.html')
dest2 = os.path.join(W, 'stochastic-site/index.html')
open(dest1, 'w').write(out)
open(dest2, 'w').write(out)
print('written', len(out)//1024, 'KB ->', dest1)
