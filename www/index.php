<?php
// fpp-Recipes UI - a single self-contained page served inside FPP (menu ->
// Content Setup -> Recipes). All logic is the inline JS below; it talks to the
// Recipes engine's JSON API on port 8941 (same host). The engine must be
// running (installed as fpp-recipes.service).
$root = dirname(__DIR__);
$ver = '';
if (is_file($root . '/VERSION')) {
    $v = trim((string)@file_get_contents($root . '/VERSION'));
    if ($v !== '') $ver = 'v' . ltrim($v, 'v');
}
?>
<style>
#rcpWrap{
  --ink:#0f1e29; --muted:#5a6672; --line:#e6ebf1; --card:#ffffff; --bg:#f1f5f9;
  --panel:#eef3f8; --panel2:#ffffff;
  --brand:#0e8a99; --brand2:#15c6da; --accent:#ff7a2f;
  --when:#0ea5bf; --if:#f59e0b; --then:#16a34a; --bad:#e23b4e; --good:#16a34a;
  --radius:16px;
  max-width:1000px; margin:14px auto 28px; padding:22px 24px 34px;
  background:var(--panel); border:1px solid #dde4ec; border-radius:24px;
  box-shadow:0 18px 44px rgba(10,30,45,.22);
  color:var(--ink) !important;
  font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  font-size:14px; line-height:1.5;
}
#rcpWrap *{box-sizing:border-box}
/* Defeat FPP dark-theme color bleed: force readable text on our light surface. */
#rcpWrap h1,#rcpWrap h2,#rcpWrap h3,#rcpWrap h4,#rcpWrap p,#rcpWrap div,#rcpWrap span,
#rcpWrap b,#rcpWrap strong,#rcpWrap td,#rcpWrap th,#rcpWrap li,#rcpWrap label,#rcpWrap small{color:var(--ink)}
#rcpWrap a{color:var(--brand)}
#rcpWrap .muted,#rcpWrap .muted *{color:var(--muted) !important}

#rcpWrap h1{font-size:28px;font-weight:800;letter-spacing:-.5px;margin:2px 0 2px;display:flex;align-items:center;gap:12px}
#rcpWrap h1 .ver{font-size:12px;color:var(--muted) !important;font-weight:700;background:#fff;border:1px solid var(--line);padding:2px 9px;border-radius:999px}
#rcpWrap .sub{color:var(--muted) !important;margin:0 0 18px;font-size:14.5px}

/* Segmented, pill-style tab bar */
#rcpWrap .tabs{display:inline-flex;gap:4px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px;margin-bottom:20px;flex-wrap:wrap;box-shadow:0 2px 10px rgba(10,30,45,.06)}
#rcpWrap .tab{padding:9px 18px;cursor:pointer;border:0;background:none;font-size:13.5px;font-weight:800;color:var(--muted) !important;border-radius:999px;transition:.12s}
#rcpWrap .tab.active{background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff !important;box-shadow:0 4px 12px rgba(14,138,153,.40)}

#rcpWrap .card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;margin-bottom:14px;box-shadow:0 6px 18px rgba(10,30,45,.07)}
#rcpWrap .row{display:flex;align-items:center;gap:10px}
#rcpWrap .spread{justify-content:space-between}
#rcpWrap .grow{flex:1}

/* Pills + keyword chips */
#rcpWrap .pill{font-size:11px;font-weight:800;padding:2px 9px;border-radius:999px;background:#e7f7f9;color:var(--brand) !important}
#rcpWrap .pill.beta{background:#fff1dd;color:#b26a0b !important}
#rcpWrap .pill.off{background:#eef0f3;color:var(--muted) !important}
#rcpWrap .pill.req-plugin{background:#efe7fb;color:#6b3fd0 !important}
#rcpWrap .pill.req-capability{background:#e3f0ff;color:#1e63c7 !important}
#rcpWrap .pill.req-trigger{background:#e6f6ea;color:#1a7f37 !important}
#rcpWrap .pill.req-hardware{background:#eef0f3;color:#51606f !important}
#rcpWrap .pill.req-content{background:#fde9f1;color:#b02a6b !important}
#rcpWrap .reqrow{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:7px 0 2px}
#rcpWrap .reqrow .reqlbl{font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
#rcpWrap .kw{font-size:10.5px;font-weight:800;letter-spacing:.4px;padding:2px 8px;border-radius:7px;color:#fff !important;display:inline-block}
#rcpWrap .kw-when{background:var(--when)} #rcpWrap .kw-if{background:var(--if)} #rcpWrap .kw-then{background:var(--then)}
#rcpWrap .arrow{color:var(--muted) !important;font-weight:800;margin:0 2px}
#rcpWrap .gtitle,#rcpWrap .rtitle{font-size:16.5px;font-weight:800;letter-spacing:-.2px}
#rcpWrap .summ{display:flex;gap:7px;align-items:center;flex-wrap:wrap;font-size:12.5px;margin-top:3px}

/* Buttons */
#rcpWrap button.btn{border:0;background:linear-gradient(135deg,var(--brand),var(--brand2));color:#fff !important;border-radius:12px;padding:9px 16px;font-weight:800;cursor:pointer;font-size:13px;width:auto;box-shadow:0 4px 12px rgba(14,138,153,.30);transition:.12s}
#rcpWrap button.btn:hover{filter:brightness(1.06);transform:translateY(-1px)}
#rcpWrap button.btn.ghost{background:#fff;color:var(--brand) !important;border:1.6px solid var(--brand);box-shadow:none}
#rcpWrap button.btn.danger{background:#fff;color:var(--bad) !important;border:1.6px solid var(--bad);box-shadow:none}
#rcpWrap button.btn.sm{padding:6px 12px;font-size:12px}
#rcpWrap button.btn.cta{width:100%;justify-content:center;margin-top:12px;font-size:14px;padding:12px;letter-spacing:.2px;background:linear-gradient(135deg,var(--accent),#ff9e5c);box-shadow:0 5px 14px rgba(255,122,47,.34)}
#rcpWrap button.add{border:2px dashed var(--brand2);background:#f0fbfc;color:var(--brand) !important;border-radius:999px;padding:8px 16px;font-weight:800;cursor:pointer}
#rcpWrap button.add:hover{background:#e3f8fb}

/* Inputs */
#rcpWrap label.f{display:block;font-weight:700;font-size:12.5px;margin:12px 0 4px;color:var(--ink) !important}
#rcpWrap input,#rcpWrap select,#rcpWrap textarea{width:100%;padding:9px 11px;border:1.5px solid var(--line);border-radius:10px;font-size:13.5px;font-family:inherit;background:#fff !important;color:var(--ink) !important}
#rcpWrap input[type=checkbox]{appearance:auto !important;-webkit-appearance:checkbox !important;width:18px !important;min-width:18px !important;height:18px !important;min-height:18px !important;flex:0 0 auto !important;padding:0 !important;margin:0 !important;border:0 !important;border-radius:0 !important;background:transparent !important;opacity:1 !important;position:static !important;accent-color:var(--accent);cursor:pointer}
#rcpWrap .block.dragging{opacity:.5}
#rcpWrap .block.dragover{outline:2px dashed var(--accent);outline-offset:2px}
#rcpWrap .grip{cursor:grab;user-select:none;color:var(--muted);font-size:15px;padding:0 6px 0 0;line-height:1}
#rcpWrap .grip:active{cursor:grabbing}
#rcpWrap input:focus,#rcpWrap select:focus,#rcpWrap textarea:focus{outline:none;border-color:var(--brand2);box-shadow:0 0 0 3px rgba(21,198,218,.18)}
#rcpWrap textarea{min-height:64px}
#rcpWrap .inline input,#rcpWrap .inline select{width:auto}

/* Editor sections, color-coded WHEN / AND IF / THEN */
#rcpWrap .sec{border-left:5px solid var(--line);padding:4px 0 8px 16px;margin:18px 0;border-radius:2px}
#rcpWrap .sec.when{border-left-color:var(--when)}
#rcpWrap .sec.if{border-left-color:var(--if)}
#rcpWrap .sec.then{border-left-color:var(--then)}
#rcpWrap .sec h3{margin:0 0 2px;font-size:16.5px;font-weight:800}
#rcpWrap .sec.when h3{color:var(--when) !important}
#rcpWrap .sec.if h3{color:var(--if) !important}
#rcpWrap .sec.then h3{color:var(--then) !important}
#rcpWrap .sec .hint{color:var(--muted) !important;font-size:12.5px;margin:0 0 8px}

#rcpWrap .block{background:#f7fafc;border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:9px 0}
#rcpWrap .block .bhead{display:flex;justify-content:space-between;align-items:center;gap:8px}
#rcpWrap .days{display:flex;gap:5px;flex-wrap:wrap}
#rcpWrap .days label{display:flex;align-items:center;gap:5px;font-weight:700;font-size:12px;background:#fff;border:1.5px solid var(--line);border-radius:9px;padding:5px 9px;cursor:pointer}
#rcpWrap .days input{width:auto}

/* Overlays / modal */
#rcpWrap .ov{position:fixed;inset:0;background:rgba(8,18,26,.55);display:none;align-items:flex-start;justify-content:center;z-index:9999;overflow:auto;padding:24px;backdrop-filter:blur(2px)}
#rcpWrap .ov.show{display:flex}
/* display/position forced: FPP's framework defines a global .modal (display:none) we must beat. */
#rcpWrap .modal{display:block !important;position:static !important;opacity:1 !important;transform:none !important;background:#fff;border-radius:20px;max-width:720px;width:100%;padding:22px;margin:auto;box-shadow:0 28px 70px rgba(8,18,26,.5)}

#rcpWrap .hookurl{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;background:#ecfbfd;border:1px solid #bfeef3;color:#0b6b78 !important;border-radius:9px;padding:7px 10px;word-break:break-all}
#rcpWrap .steps{margin:6px 0 0;padding-left:20px}
#rcpWrap .steps li{margin:4px 0}
#rcpWrap .setup-h{font-weight:700;font-size:11.5px;margin:11px 0 1px;color:#0e7f8c;text-transform:uppercase;letter-spacing:.04em}

/* Toggle switch */
#rcpWrap .sw{position:relative;width:44px;height:25px;flex:0 0 44px}
#rcpWrap .sw input{opacity:0;width:0;height:0;position:absolute}
#rcpWrap .sw span{position:absolute;inset:0;background:#cdd5de;border-radius:999px;transition:.15s;cursor:pointer}
#rcpWrap .sw span:before{content:"";position:absolute;width:19px;height:19px;left:3px;top:3px;background:#fff;border-radius:50%;transition:.15s;box-shadow:0 1px 3px rgba(0,0,0,.3)}
#rcpWrap .sw input:checked+span{background:var(--good)}
#rcpWrap .sw input:checked+span:before{transform:translateX(19px)}

#rcpWrap pre.log{background:#0c1a24;color:#aee9f2 !important;border-radius:12px;padding:14px;font-size:12px;max-height:460px;overflow:auto;white-space:pre-wrap}
#rcpWrap .warn{background:#fff4e0;border:1px solid #f3d39a;color:#8a5a0f !important;border-radius:12px;padding:11px 13px;font-size:12.5px;margin-bottom:14px}
#rcpWrap .warn *{color:#8a5a0f !important}
#rcpWrap .err{background:#fdECEC;border:1px solid #f3b3b3;color:#9a2a2a !important;border-radius:12px;padding:11px 13px;font-size:12.5px;margin-bottom:14px}
#rcpWrap .err *{color:#9a2a2a !important}
</style>

<div id="rcpWrap">
  <h1>&#127860; Recipes <span class="ver"><?= htmlspecialchars($ver) ?></span></h1>
  <p class="sub">If-this-then-that automations for your light show, in plain English.</p>

  <div id="rcpBanner"></div>

  <div class="tabs">
    <button class="tab active" data-tab="recipes">My Recipes</button>
    <button class="tab" data-tab="gallery">Recipe Gallery</button>
    <button class="tab" data-tab="devices">Devices</button>
    <button class="tab" data-tab="settings">Settings</button>
    <button class="tab" data-tab="log">Log</button>
  </div>

  <div id="tab-recipes" class="tabpane"></div>
  <div id="tab-gallery" class="tabpane" hidden></div>
  <div id="tab-devices" class="tabpane" hidden></div>
  <div id="tab-settings" class="tabpane" hidden></div>
  <div id="tab-log" class="tabpane" hidden></div>

  <div class="ov" id="rcpOv"><div class="modal" id="rcpModal"></div></div>
</div>

<script>
(function(){
  "use strict";
  const W = document.getElementById('rcpWrap');
  // The browser must stay same-origin: FPP's Content-Security-Policy (connect-src
  // 'self') blocks fetching the engine's port directly, so UI calls go through a
  // PHP proxy on FPP's own origin (www/api.php). ENGINE is only for showing the
  // device-facing webhook URL (devices/IFTTT aren't subject to the page CSP).
  const PROXY = 'plugin.php?plugin=fpp-Recipes&nopage=1&page=www/api.php&path=';
  const ENGINE = location.protocol + '//' + location.hostname + ':8941';
  const DOW = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  let CAT = null, CFG = null, STATUS = null;

  const $ = (s,r)=> (r||W).querySelector(s);
  const el = (h)=>{ const d=document.createElement('div'); d.innerHTML=h.trim(); return d.firstElementChild; };
  const esc = (s)=> String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const uuid = ()=> (crypto.randomUUID ? crypto.randomUUID() : 'r-'+Date.now()+'-'+Math.random().toString(16).slice(2));

  async function api(path, opts){
    const r = await fetch(PROXY+encodeURIComponent(path), Object.assign({cache:'no-store'}, opts||{}));
    if(!r.ok && r.status!==404) throw new Error('HTTP '+r.status);
    return r.json().catch(()=>({}));
  }

  function banner(){
    const b = $('#rcpBanner'); b.innerHTML='';
    if(!STATUS){ b.appendChild(el('<div class="err">Can\'t reach the Recipes engine. Is the <code>fpp-recipes</code> service running? Try <code>sudo systemctl restart fpp-recipes</code>.</div>')); }
  }

  // ---- catalog lookups ----
  const catList = (kind)=> (CAT&&CAT[kind])||[];
  const catOf = (kind,type)=> catList(kind).find(x=>x.type===type);

  // ============================================================ TABS
  function showTab(name){
    W.querySelectorAll('.tab').forEach(t=>t.classList.toggle('active', t.dataset.tab===name));
    W.querySelectorAll('.tabpane').forEach(p=>p.hidden = (p.id!=='tab-'+name));
    if(name==='log') renderLog();
  }
  W.querySelectorAll('.tab').forEach(t=> t.onclick=()=>showTab(t.dataset.tab));

  // ============================================================ MY RECIPES
  function recipeStatus(id){ return (STATUS&&STATUS.recipes||[]).find(r=>r.id===id)||{}; }

  function renderRecipes(){
    const p = $('#tab-recipes'); p.innerHTML='';
    p.appendChild(el('<div class="row spread" style="margin-bottom:10px"><div class="muted">'+((CFG.recipes||[]).length)+' recipe(s)</div><button class="btn" id="newRecipe">+ New recipe</button></div>'));
    $('#newRecipe',p).onclick = ()=> openEditor(null);
    if(!(CFG.recipes||[]).length){
      p.appendChild(el('<div class="card muted">No recipes yet. Start from the <b>Recipe Gallery</b>, or make a <b>New recipe</b>.</div>'));
      return;
    }
    (CFG.recipes||[]).forEach(r=>{
      const st = recipeStatus(r.id);
      const hasHook = (r.triggers||[]).some(t=>t.type==='webhook');
      const last = st.lastFired ? new Date(st.lastFired*1000).toLocaleString() : 'never';
      const c = el('<div class="card"></div>');
      c.appendChild(el(
        '<div class="row spread">'
        +'<div class="row" style="gap:10px"><label class="sw"><input type="checkbox" '+(r.enabled!==false?'checked':'')+'><span></span></label>'
        +'<div><div class="rtitle">'+esc(r.name||'(untitled)')+'</div>'
        +'<div class="muted" style="font-size:12px">'+summarize(r)+' &middot; last run: '+esc(last)+'</div></div></div>'
        +'<div class="row" style="gap:6px">'
        + (r.exposeVoice&&r.exposeVoice.enabled?'<span class="pill">&#127908; voice</span>':'')
        +'<button class="btn ghost sm" data-a="test">Test</button>'
        +'<button class="btn ghost sm" data-a="edit">Edit</button>'
        +'<button class="btn danger sm" data-a="del">Delete</button>'
        +'</div></div>'));
      if(hasHook){
        c.appendChild(el('<div style="margin-top:10px"><div class="muted" style="font-size:12px;font-weight:600">Webhook URL (point your device/IFTTT here):</div><div class="hookurl">'+esc(ENGINE)+'/hook/'+esc(r.id)+'</div></div>'));
      }
      $('.sw input',c).onchange = (e)=>{ r.enabled=e.target.checked; save(); };
      $('[data-a="test"]',c).onclick = ()=> api('/api/test/'+encodeURIComponent(r.id),{method:'POST'}).then(()=>toast('Test fired'));
      $('[data-a="edit"]',c).onclick = ()=> openEditor(r);
      $('[data-a="del"]',c).onclick = ()=>{ if(confirm('Delete "'+(r.name||'')+'"?')){ CFG.recipes=CFG.recipes.filter(x=>x!==r); save(); } };
      p.appendChild(c);
    });
  }

  const REQ_KIND={plugin:'Requires another FPP plugin',capability:'Requires a Recipes feature to be set up',trigger:'Needs an outside event to set it off',hardware:'Needs this wiring or device',content:'Content you supply'};
  function reqTitle(r){ const base=REQ_KIND[r.type]||'Prerequisite'; return r.note?base+' - '+r.note:base; }

  function summarize(r){
    const t=(r.triggers||[]).map(x=>{const c=catOf('triggers',x.type);return c?c.label:x.type;}).join(' or ')||'?';
    const a=(r.actions||[]).map(x=>{const c=catOf('actions',x.type);return c?c.label:x.type;}).join(', ')||'?';
    return '<span class="kw kw-when">WHEN</span> '+esc(t)+' <span class="arrow">&rarr;</span> <span class="kw kw-then">THEN</span> '+esc(a);
  }

  // ============================================================ EDITOR
  let EDIT = null;
  function openEditor(recipe){
    EDIT = recipe ? JSON.parse(JSON.stringify(recipe)) : {
      id: uuid(), name:'', enabled:true, cooldownSec:0,
      triggers:[], conditions:[], actions:[], exposeVoice:{enabled:false,name:'',offActions:[]}
    };
    if(!EDIT.exposeVoice) EDIT.exposeVoice={enabled:false,name:'',offActions:[]};
    drawEditor();
    $('#rcpOv').classList.add('show');
  }
  function closeEditor(){ $('#rcpOv').classList.remove('show'); EDIT=null; }

  function drawEditor(){
    const m = $('#rcpModal'); m.innerHTML='';
    m.appendChild(el('<div class="row spread"><h2 style="margin:0;font-size:18px">'+(EDIT.name?esc(EDIT.name):'New recipe')+'</h2><button class="btn ghost sm" id="xClose">Close</button></div>'));
    m.appendChild(el('<label class="f">Recipe name</label>'));
    const nm = el('<input type="text" placeholder="e.g. Snow machine on button" value="'+esc(EDIT.name)+'">');
    nm.oninput=e=>{EDIT.name=e.target.value;}; m.appendChild(nm);

    m.appendChild(section('triggers','When','A trigger starts the recipe. Add more than one and ANY of them starts it.'));
    m.appendChild(section('conditions','And if (optional)','Every condition must be true right now, or the recipe won\'t run.'));
    m.appendChild(section('actions','Then do','These actions run in order when the recipe fires.'));

    // cooldown + voice
    const extra = el('<div class="sec"></div>');
    extra.appendChild(el('<h3>Options</h3>'));
    const cd = el('<div class="inline row" style="gap:6px"><label class="f" style="margin:0">Cooldown (seconds, 0 = none)</label></div>');
    const cdi = el('<input type="number" min="0" style="width:90px" value="'+(EDIT.cooldownSec||0)+'">');
    cdi.oninput=e=>{EDIT.cooldownSec=parseInt(e.target.value||'0',10);}; cd.appendChild(cdi); extra.appendChild(cd);

    const vx = el('<div class="block"></div>');
    vx.appendChild(el('<div class="bhead"><div><b>&#127908; Expose to voice (Alexa / Google)</b> <span class="pill beta">beta</span><div class="muted" style="font-size:12px">Appears as a smart light you can turn on by voice.</div></div><label class="sw"><input type="checkbox" id="vEn" '+(EDIT.exposeVoice.enabled?'checked':'')+'><span></span></label></div>'));
    const vbody = el('<div id="vBody" '+(EDIT.exposeVoice.enabled?'':'hidden')+'><label class="f">Spoken name</label></div>');
    const vnm = el('<input type="text" value="'+esc(EDIT.exposeVoice.name)+'" placeholder="e.g. Finale">');
    vnm.oninput=e=>{EDIT.exposeVoice.name=e.target.value;}; vbody.appendChild(vnm);
    vx.appendChild(vbody); extra.appendChild(vx);
    $('#vEn',vx).onchange=e=>{EDIT.exposeVoice.enabled=e.target.checked; $('#vBody',vx).hidden=!e.target.checked;};
    m.appendChild(extra);

    const foot = el('<div class="row spread" style="margin-top:16px"><button class="btn danger ghost sm" id="xCancel">Cancel</button><button class="btn" id="xSave">Save recipe</button></div>');
    m.appendChild(foot);
    $('#xClose',m).onclick=closeEditor; $('#xCancel',m).onclick=closeEditor;
    $('#xSave',m).onclick=saveEditor;
  }

  function section(kind,title,hint){
    const cls = {triggers:'when',conditions:'if',actions:'then'}[kind]||'';
    const s = el('<div class="sec '+cls+'"><h3>'+esc(title)+'</h3><div class="hint">'+esc(hint)+'</div></div>');
    const list = el('<div></div>'); s.appendChild(list);
    (EDIT[kind]||[]).forEach((item,idx)=> list.appendChild(itemBlock(kind,item,idx)));
    const singular = {triggers:'trigger',conditions:'condition',actions:'action'}[kind];
    const add = el('<button class="add">+ Add '+singular+'</button>');
    add.onclick=()=> pickType(kind,(type)=>{
      const c=catOf(kind,type); const params={};
      (c.params||[]).forEach(f=> params[f.key]= (f.default!==undefined? JSON.parse(JSON.stringify(f.default)) : ''));
      EDIT[kind]=EDIT[kind]||[]; EDIT[kind].push({type:type,params:params});
      drawEditor();
    });
    s.appendChild(add);
    return s;
  }

  function itemBlock(kind,item,idx){
    const c = catOf(kind,item.type)||{type:item.type,label:item.type,params:[]};
    const b = el('<div class="block"></div>');
    b.appendChild(el('<div class="bhead"><div class="row" style="gap:6px;align-items:center"><span class="grip" title="Drag to reorder">&#9776;</span><div><b>'+esc(c.label)+'</b>'+(c.beta?' <span class="pill beta">beta</span>':'')+(c.help?'<div class="muted" style="font-size:12px">'+esc(c.help)+'</div>':'')+'</div></div><button class="btn danger sm" data-x>Remove</button></div>'));
    $('[data-x]',b).onclick=()=>{ EDIT[kind].splice(idx,1); drawEditor(); };
    // drag to reorder - only the grip arms dragging, so text fields stay selectable
    const grip=$('.grip',b);
    const clearDrag=()=>{ b.setAttribute('draggable','false'); b.classList.remove('dragging'); };
    grip.addEventListener('mousedown',()=> b.setAttribute('draggable','true'));
    grip.addEventListener('mouseup',clearDrag);
    b.addEventListener('dragstart',e=>{ e.dataTransfer.setData('text/plain',String(idx)); e.dataTransfer.effectAllowed='move'; b.classList.add('dragging'); });
    b.addEventListener('dragend',clearDrag);
    b.addEventListener('dragover',e=>{ e.preventDefault(); e.dataTransfer.dropEffect='move'; b.classList.add('dragover'); });
    b.addEventListener('dragleave',()=> b.classList.remove('dragover'));
    b.addEventListener('drop',e=>{ e.preventDefault(); b.classList.remove('dragover'); const from=parseInt(e.dataTransfer.getData('text/plain'),10), to=idx; if(isNaN(from)||from===to) return; const arr=EDIT[kind]; const [m]=arr.splice(from,1); arr.splice(to,0,m); drawEditor(); });
    const fields = el('<div></div>');
    (c.params||[]).forEach(f=>{
      if(f.showIf){ for(const k in f.showIf){ if((item.params||{})[k]!==f.showIf[k]) return; } }
      fields.appendChild(fieldFor(f,item.params,()=>drawEditor()));
    });
    b.appendChild(fields);
    return b;
  }

  // field renderer -> writes into paramsObj[key]
  function fieldFor(f, paramsObj, onStruct){
    paramsObj = paramsObj||{};
    const wrap = el('<div></div>');
    if(f.type!=='checkbox') wrap.appendChild(el('<label class="f">'+esc(f.label)+'</label>'));
    let inp;
    const v = paramsObj[f.key];
    if(f.type==='select' || f.type==='fppcommand' || f.type==='fpppreset'){
      inp = el('<select></select>');
      if(f.type==='fppcommand'){
        inp.appendChild(el('<option value="">-- pick an FPP command --</option>'));
        (window.__fppcmds||[]).forEach(nm=> inp.appendChild(el('<option '+(nm===v?'selected':'')+'>'+esc(nm)+'</option>')));
        if(v && !(window.__fppcmds||[]).includes(v)) inp.appendChild(el('<option selected>'+esc(v)+'</option>'));
      } else if(f.type==='fpppreset'){
        const presets=window.__fpppresets||[];
        inp.appendChild(el('<option value="">'+(presets.length?'-- pick a command preset --':'(no command presets found on this box)')+'</option>'));
        presets.forEach(nm=> inp.appendChild(el('<option '+(nm===v?'selected':'')+'>'+esc(nm)+'</option>')));
        if(v && !presets.includes(v)) inp.appendChild(el('<option selected>'+esc(v)+'</option>'));
      } else {
        (f.options||[]).forEach(o=> inp.appendChild(el('<option value="'+esc(o.v)+'" '+(o.v===v?'selected':'')+'>'+esc(o.t)+'</option>')));
      }
      inp.onchange=e=>{ paramsObj[f.key]=e.target.value; if(f.showIf||f.type==='select') onStruct&&onStruct(); };
    } else if(f.type==='checkbox'){
      const lab=el('<label class="row" style="gap:8px;font-weight:600;margin-top:8px"><input type="checkbox" style="width:auto" '+(v?'checked':'')+'><span>'+esc(f.label)+'</span></label>');
      $('input',lab).onchange=e=>{paramsObj[f.key]=e.target.checked;};
      return lab;
    } else if(f.type==='textarea'){
      inp=el('<textarea></textarea>'); inp.value=v||''; inp.oninput=e=>{paramsObj[f.key]=e.target.value;};
    } else if(f.type==='time'){
      inp=el('<input type="time">'); inp.value=v||''; inp.oninput=e=>{paramsObj[f.key]=e.target.value;};
    } else if(f.type==='number'){
      inp=el('<input type="number">'); inp.value=(v==null?'':v); inp.oninput=e=>{paramsObj[f.key]=parseFloat(e.target.value||'0');};
    } else if(f.type==='days'){
      inp=el('<div class="days"></div>');
      const cur = Array.isArray(v)?v:[];
      DOW.forEach((d,i)=>{ const l=el('<label><input type="checkbox" '+(cur.includes(i)?'checked':'')+'>'+d+'</label>');
        $('input',l).onchange=e=>{ let a=Array.isArray(paramsObj[f.key])?paramsObj[f.key]:[]; a=a.filter(x=>x!==i); if(e.target.checked)a.push(i); a.sort(); paramsObj[f.key]=a; };
        inp.appendChild(l); });
    } else if(f.type==='args'){
      inp=el('<div></div>');
      const redraw=()=>{ inp.innerHTML=''; const arr=Array.isArray(paramsObj[f.key])?paramsObj[f.key]:[];
        arr.forEach((a,i)=>{ const rowd=el('<div class="row" style="gap:6px;margin-bottom:4px"><input type="text" value="'+esc(a)+'"><button class="btn danger sm">x</button></div>');
          $('input',rowd).oninput=e=>{arr[i]=e.target.value;}; $('button',rowd).onclick=()=>{arr.splice(i,1); paramsObj[f.key]=arr; redraw();}; inp.appendChild(rowd); });
        const addb=el('<button class="btn ghost sm">+ add argument</button>'); addb.onclick=()=>{ (paramsObj[f.key]=arr).push(''); redraw(); }; inp.appendChild(addb);
      };
      if(!Array.isArray(paramsObj[f.key])) paramsObj[f.key]=[];
      redraw();
    } else {
      inp=el('<input type="text">'); inp.value=(v==null?'':v); inp.oninput=e=>{paramsObj[f.key]=e.target.value;};
    }
    wrap.appendChild(inp);
    return wrap;
  }

  function pickType(kind,cb){
    const items = catList(kind);
    const groups = {};
    items.forEach(i=>{ (groups[i.group||'Other']=groups[i.group||'Other']||[]).push(i); });
    const m=$('#rcpModal2')||el('<div class="ov show" id="rcpOv2"><div class="modal" id="rcpModal2" style="max-width:520px"></div></div>');
    if(!$('#rcpOv2')) W.appendChild(m);
    const box=$('#rcpModal2'); box.innerHTML='';
    box.appendChild(el('<div class="row spread"><h2 style="margin:0;font-size:17px">Add '+{triggers:'a trigger',conditions:'a condition',actions:'an action'}[kind]+'</h2><button class="btn ghost sm" id="pkX">Close</button></div>'));
    Object.keys(groups).forEach(g=>{
      box.appendChild(el('<div class="muted" style="font-weight:700;margin:12px 0 4px">'+esc(g)+'</div>'));
      groups[g].forEach(i=>{ const b=el('<div class="card" style="margin:4px 0;cursor:pointer;padding:10px 12px"><b>'+esc(i.label)+'</b>'+(i.beta?' <span class="pill beta">beta</span>':'')+(i.help?'<div class="muted" style="font-size:12px">'+esc(i.help)+'</div>':'')+'</div>');
        b.onclick=()=>{ $('#rcpOv2').remove(); cb(i.type); }; box.appendChild(b); });
    });
    $('#pkX',box).onclick=()=> $('#rcpOv2').remove();
  }

  function saveEditor(){
    if(!EDIT.name.trim()){ alert('Give your recipe a name.'); return; }
    if(!(EDIT.triggers||[]).length){ alert('Add at least one trigger (the WHEN).'); return; }
    if(!(EDIT.actions||[]).length){ alert('Add at least one action (the THEN).'); return; }
    CFG.recipes = CFG.recipes||[];
    const ix = CFG.recipes.findIndex(r=>r.id===EDIT.id);
    if(ix>=0) CFG.recipes[ix]=EDIT; else CFG.recipes.push(EDIT);
    closeEditor(); save();
  }

  // ============================================================ GALLERY
  function renderGallery(){
    const p=$('#tab-gallery'); p.innerHTML='';
    p.appendChild(el('<p class="muted">Pick a recipe to start from. It\'s copied into <b>My Recipes</b> so you can tweak it. The <b>Needs</b> tags show what a recipe depends on before it\'ll work.</p>'));
    (CAT.gallery||[]).forEach(g=>{
      const reqs=(Array.isArray(g.requires)&&g.requires.length)
        ? '<div class="reqrow"><span class="reqlbl">Needs</span>'+g.requires.map(r=>'<span class="pill req-'+esc(r.type||'hardware')+'" title="'+esc(reqTitle(r))+'">'+esc(r.label||'')+'</span>').join('')+'</div>'
        : '';
      const setup=(Array.isArray(g.setup)&&g.setup.length)
        ? '<div class="setup-h">Before you use it</div><ol class="steps">'+g.setup.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ol>'
        : '';
      const c=el('<div class="card"><div class="gtitle">'+esc(g.name)+'</div><div class="muted" style="font-size:13px;margin:3px 0 7px">'+esc(g.description||'')+'</div>'+reqs+'<div class="summ">'+summarize(g)+'</div>'+setup+'<button class="btn cta">Add to my recipes</button></div>');
      $('button',c).onclick=()=>{ const copy=JSON.parse(JSON.stringify(g)); copy.id=uuid(); copy.name=g.name; CFG.recipes=CFG.recipes||[]; CFG.recipes.push(copy); save().then(()=>{showTab('recipes'); toast('Added "'+g.name+'"');}); };
      p.appendChild(c);
    });
  }

  // ============================================================ DEVICES
  function renderDevices(){
    const p=$('#tab-devices'); p.innerHTML='';
    p.appendChild(el('<p class="muted">Use everyday devices to trigger your show - no Home Assistant needed. Make a recipe, then follow the steps to point the device at it.</p>'));
    (CAT.devices||[]).forEach(d=>{
      const c=el('<div class="card"><div class="row spread"><div><b>'+esc(d.label)+'</b>'+(d.beta?' <span class="pill beta">beta</span>':'')+' <span class="pill">Tier '+esc(d.tier)+'</span><div class="muted" style="font-size:12.5px;margin-top:3px">'+esc(d.summary||'')+'</div></div></div><ol class="steps">'+(d.steps||[]).map(s=>'<li>'+esc(s)+'</li>').join('')+'</ol></div>');
      p.appendChild(c);
    });
  }

  // ============================================================ SETTINGS
  function renderSettings(){
    const p=$('#tab-settings'); p.innerHTML='';
    const s=CFG.settings||{};
    p.appendChild(el('<div class="warn">MQTT, the Hue bridge, and the port take effect after a service restart: <code>sudo systemctl restart fpp-recipes</code>.</div>'));
    const f=el('<div class="card"></div>');
    const addF=(label,node)=>{ f.appendChild(el('<label class="f">'+esc(label)+'</label>')); f.appendChild(node); };
    const txt=(val,ph)=>{ const i=el('<input type="text" value="'+esc(val==null?'':val)+'" placeholder="'+esc(ph||'')+'">'); return i; };
    const num=(val)=>{ const i=el('<input type="number" value="'+(val==null?'':val)+'">'); return i; };

    f.appendChild(el('<h3 style="margin:0 0 4px">General</h3>'));
    const scan=num(s.scanMs); addF('Scan interval (ms) - how often FPP state is checked',scan);
    f.appendChild(el('<div class="muted" style="font-size:12px;margin-top:4px">API + webhook port: <b>'+(s.apiPort||8941)+'</b> (change in config.json)</div>'));
    const cpEn=el('<label class="row" style="gap:8px;font-weight:600;margin-top:10px"><input type="checkbox" style="width:auto" '+((s.autoPreset!==false)?'checked':'')+'><span>Auto-create a CrowdPlay command preset for each webhook recipe</span></label>');
    f.appendChild(cpEn);
    f.appendChild(el('<div class="muted" style="font-size:12px;margin-top:2px">Makes a <b>Recipe: &lt;name&gt;</b> preset that calls the recipe\'s webhook, so you can expose it in CrowdPlay without building a URL command. Only presets Recipes made are touched.</div>'));
    const fppLoc=(STATUS&&STATUS.fppLocation)||{};
    const curLoc=s.location||{}; const autoLoc=(curLoc.lat==null||curLoc.lon==null);
    f.appendChild(el('<h3 style="margin:16px 0 4px">Location <span class="muted" style="font-weight:600;font-size:12px">(for sunset/sunrise triggers)</span></h3>'));
    f.appendChild(el('<div class="muted" style="font-size:12px;margin-bottom:6px">FPP\'s saved location: <b>'+(fppLoc.lat!=null?esc(fppLoc.lat)+', '+esc(fppLoc.lon):'not set in FPP')+'</b> &middot; <span>Status &rarr; FPP Settings &rarr; Localization</span></div>'));
    const locAuto=el('<label class="row" style="gap:8px;font-weight:700;margin-bottom:6px"><input type="checkbox" style="width:auto" '+(autoLoc?'checked':'')+'><span>Use FPP\'s location automatically</span></label>');
    f.appendChild(locAuto);
    const locBox=el('<div id="locBox" '+(autoLoc?'hidden':'')+'></div>');
    const lat=txt(autoLoc?'':curLoc.lat,'e.g. 40.88371'); const lon=txt(autoLoc?'':curLoc.lon,'e.g. -74.30598');
    locBox.appendChild(el('<label class="f">Exact latitude</label>')); locBox.appendChild(lat);
    locBox.appendChild(el('<label class="f">Exact longitude</label>')); locBox.appendChild(lon);
    f.appendChild(locBox);
    $('input',locAuto).onchange=e=>{ locBox.hidden=e.target.checked; };

    f.appendChild(el('<h3 style="margin:16px 0 4px">Notifications</h3>'));
    const ntfySrv=txt((s.notify&&s.notify.ntfy||{}).server,'https://ntfy.sh');
    const ntfyTop=txt((s.notify&&s.notify.ntfy||{}).topic,'your-unique-topic');
    addF('ntfy server',ntfySrv); addF('ntfy default topic',ntfyTop);
    const poTok=txt((s.notify&&s.notify.pushover||{}).token,''); const poUsr=txt((s.notify&&s.notify.pushover||{}).user,'');
    addF('Pushover token',poTok); addF('Pushover user',poUsr);

    f.appendChild(el('<h3 style="margin:16px 0 4px">MQTT</h3>'));
    const mEn=el('<label class="row" style="gap:8px;font-weight:600"><input type="checkbox" style="width:auto" '+((s.mqtt&&s.mqtt.enabled)?'checked':'')+'><span>Enable MQTT (needs paho-mqtt)</span></label>'); f.appendChild(mEn);
    const mHost=txt(s.mqtt&&s.mqtt.host,'192.168.0.x'); const mPort=num((s.mqtt&&s.mqtt.port)||1883);
    const mUser=txt(s.mqtt&&s.mqtt.username,''); const mPass=txt(s.mqtt&&s.mqtt.password,''); const mBase=txt((s.mqtt&&s.mqtt.baseTopic)||'recipes','recipes');
    addF('Broker host',mHost); addF('Broker port',mPort); addF('Username',mUser); addF('Password',mPass); addF('Base topic (for publishes without a /)',mBase);

    f.appendChild(el('<h3 style="margin:16px 0 4px">Voice (Alexa / Google) <span class="pill beta">beta</span></h3>'));
    const hEn=el('<label class="row" style="gap:8px;font-weight:600"><input type="checkbox" style="width:auto" '+((s.hue&&s.hue.enabled)?'checked':'')+'><span>Emulate a Hue bridge for voice control</span></label>'); f.appendChild(hEn);
    const hName=txt((s.hue&&s.hue.bridgeName)||'FPP Recipes','FPP Recipes'); addF('Bridge name',hName);

    const sv=el('<div style="margin-top:16px"><button class="btn">Save settings</button></div>');
    $('button',sv).onclick=()=>{
      s.scanMs=parseInt(scan.value||'500',10);
      s.autoPreset=$('input',cpEn).checked;
      s.location = $('input',locAuto).checked ? {lat:null, lon:null} : {lat: lat.value?parseFloat(lat.value):null, lon: lon.value?parseFloat(lon.value):null};
      s.notify={ntfy:{server:ntfySrv.value,topic:ntfyTop.value},pushover:{token:poTok.value,user:poUsr.value}};
      s.mqtt={enabled:$('input',mEn).checked,host:mHost.value,port:parseInt(mPort.value||'1883',10),username:mUser.value,password:mPass.value,baseTopic:mBase.value};
      s.hue={enabled:$('input',hEn).checked,bridgeName:hName.value};
      CFG.settings=s; save().then(()=>toast('Settings saved - restart the service for MQTT/Hue/port'));
    };
    f.appendChild(sv);
    p.appendChild(f);
  }

  // ============================================================ LOG
  async function renderLog(){
    const p=$('#tab-log'); p.innerHTML='<div class="muted">Loading...</div>';
    try{ STATUS=await api('/api/status'); }catch(e){}
    const lines=(STATUS&&STATUS.log||[]).join('\n')||'(no log yet)';
    p.innerHTML='';
    p.appendChild(el('<div class="row spread" style="margin-bottom:8px"><div class="muted">FPP: <b>'+esc((STATUS&&STATUS.fpp&&STATUS.fpp.status)||'?')+'</b> &middot; playlist: '+esc((STATUS&&STATUS.fpp&&STATUS.fpp.playlist)||'-')+' &middot; MQTT: '+((STATUS&&STATUS.mqtt&&STATUS.mqtt.connected)?'connected':'off')+'</div><button class="btn ghost sm" id="lgR">Refresh</button></div>'));
    p.appendChild(el('<pre class="log">'+esc(lines)+'</pre>'));
    $('#lgR',p).onclick=renderLog;
  }

  // ============================================================ SAVE/LOAD
  function toast(msg){ const t=el('<div style="position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#1f2430;color:#fff;padding:10px 16px;border-radius:10px;z-index:99999">'+esc(msg)+'</div>'); document.body.appendChild(t); setTimeout(()=>t.remove(),1800); }

  async function save(){
    try{ await api('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(CFG)}); }
    catch(e){ alert('Save failed: '+e.message); return; }
    try{ STATUS=await api('/api/status'); }catch(e){}
    renderRecipes();
  }

  async function boot(){
    try{
      CAT = await api('/api/catalog');
      CFG = await api('/api/config');
      STATUS = await api('/api/status');
      try{ const cmds=await api('/api/fppcommands'); window.__fppcmds=(Array.isArray(cmds)?cmds:[]).map(c=> typeof c==='string'?c:(c.name||c.command||'')).filter(Boolean).sort(); }catch(e){ window.__fppcmds=[]; }
      try{ const pr=await api('/api/presets'); window.__fpppresets=(Array.isArray(pr)?pr:[]).map(x=> typeof x==='string'?x:(x&&x.name||'')).filter(Boolean); }catch(e){ window.__fpppresets=[]; }
    }catch(e){ STATUS=null; }
    banner();
    if(CAT&&CFG){ renderRecipes(); renderGallery(); renderDevices(); renderSettings(); }
  }
  boot();
})();
</script>
