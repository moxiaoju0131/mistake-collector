# -*- coding: utf-8 -*-
"""错题归档脚本：复制图片到错题本、去重、写入索引、重建「错题桌面.html」。
仅用 Python 标准库。支持 --init 仅初始化，--card-id 向已有卡片补图/补笔记。
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".heic"}


def load_store(root: Path):
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(parents=True, exist_ok=True)
    f = data_dir / "cards.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8")), f
    store = {"cards": []}
    f.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")
    return store, f


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def unique_id(store):
    base = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    existing = {c["id"] for c in store["cards"]}
    i = 0
    while True:
        cand = base if i == 0 else f"{base}-{i}"
        if cand not in existing:
            return cand
        i += 1
        time.sleep(0.01)


def build_html(store) -> str:
    payload = json.dumps(store, ensure_ascii=False).replace("</", "<\\/")
    tpl = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>错题桌面</title>
<style>
:root{--bg:#f4f6f9;--card:#fff;--ink:#1f2937;--muted:#6b7280;--line:#e5e7eb;--accent:#2f6fed;--green:#16a34a;--red:#dc2626;--amber:#d97706}
*{box-sizing:border-box}
body{margin:0;font-family:"Microsoft YaHei","Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 20px 10px;z-index:10;box-shadow:0 2px 6px rgba(0,0,0,.03)}
h1{margin:0 0 8px;font-size:20px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
h1 .sub{font-size:12px;font-weight:normal;color:var(--muted)}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:6px}
button{cursor:pointer;border:1px solid var(--line);background:#fff;border-radius:6px;padding:5px 11px;font-size:13px;color:var(--ink);display:inline-flex;align-items:center;gap:5px;transition:all .12s}
button:hover{border-color:var(--accent)}
button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%}
.cnt{font-size:11px;opacity:.78}
input[type=search]{flex:1;min-width:160px;max-width:320px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;font-size:13px;background:#fff}
.stats{font-size:12px;color:var(--muted);margin-top:7px;display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.tip{background:#fff8e6;border:1px solid #fde68a;color:#92400e;font-size:12px;padding:7px 12px;border-radius:7px;margin-top:8px;line-height:1.5}
main{padding:16px 20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px;display:flex;flex-direction:column;gap:9px}
.card.mastered{border-color:#bbf7d0;background:#fcfffd}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.title{font-weight:600;font-size:15px;line-height:1.4}
.meta{font-size:11px;color:var(--muted);white-space:nowrap}
.badge{display:inline-block;color:#fff;border-radius:4px;padding:2px 8px;font-size:12px;margin-right:6px;vertical-align:1px}
.tag{display:inline-block;background:#f0f2f5;color:#4b5563;border-radius:4px;padding:2px 7px;font-size:11px;margin:2px 4px 0 0}
.prog{display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:#f8fafc;border:1px solid #eef2f7;border-radius:6px;padding:6px 9px;font-size:12px}
.bars{font-weight:700;letter-spacing:2px;color:var(--accent);font-size:14px}
.due-today{color:var(--red);font-weight:600}
.due-future{color:var(--muted)}
.imgs{display:flex;flex-wrap:wrap;gap:6px}
.imgs img{height:195px;max-width:100%;object-fit:contain;border:1px solid var(--line);border-radius:6px;background:#fafafa;cursor:zoom-in}
pre{white-space:pre-wrap;word-break:break-word;font-family:inherit;font-size:13px;margin:4px 0;line-height:1.6;background:#f8f9fb;padding:9px;border-radius:6px}
.ans-box{border:1px dashed #cbd5e1;border-radius:8px;padding:8px;background:#fafbfc}
.ans-box.open{border-style:solid;border-color:#fcd34d;background:#fffbeb}
.btn-eye{width:100%;justify-content:center;font-weight:600;background:#f1f5f9;border-color:#cbd5e1;color:#334155;padding:7px 10px}
.btn-eye.open{background:#fef3c7;border-color:#f59e0b;color:#92400e}
.ans-body{margin-top:8px}
.ans-body pre{background:#fff;border:1px solid #fde68a;color:#1f2937}
.acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:auto;padding-top:4px}
.btn-pass{border-color:#86efac;background:#f0fdf4;color:#166534;font-weight:600}
.btn-pass:hover{background:#dcfce7}
.btn-fail{border-color:#fca5a5;background:#fef2f2;color:#991b1b;font-weight:600}
.btn-fail:hover{background:#fee2e2}
.btn-now{font-size:12px;color:var(--muted)}
.empty{grid-column:1/-1;text-align:center;color:var(--muted);padding:60px 0;line-height:1.8}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#111827;color:#fff;padding:9px 18px;border-radius:20px;font-size:13px;display:none;z-index:200;box-shadow:0 4px 14px rgba(0,0,0,.2)}
#lightbox{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;z-index:100}
#lightbox img{max-width:92vw;max-height:88vh}
#lightbox .nav{position:absolute;top:50%;transform:translateY(-50%);font-size:24px;padding:14px 16px;background:#fff}
.mgr{display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:#f8fafc;border:1px dashed #cbd5e1;border-radius:8px;padding:7px 10px;margin-top:6px;font-size:12px}
.mgr .chip{display:inline-flex;align-items:center;gap:4px;background:#eef2ff;color:#3730a3;border-radius:14px;padding:2px 6px 2px 9px;font-size:12px}
.mgr .chip button{border:none;background:transparent;color:#dc2626;font-weight:700;padding:0 3px;font-size:13px;line-height:1}
.mgr input{padding:4px 8px;border:1px solid var(--line);border-radius:6px;font-size:12px;width:140px}
.mgr .mgr-note{color:var(--muted);font-size:11px}
.mgr-btn{border-style:dashed;color:#475569}
@media print{header .bar,header .tip,.mgr,.acts,.btn-eye{display:none!important}header{position:static;border:none}.card{break-inside:avoid}.ans-body{display:none!important}main{grid-template-columns:1fr 1fr}}
</style>
</head>
<body>
<header>
  <h1>错题桌面 <span class="sub">小眼睛遮答案 · 1-3-7天间隔重做 · 每7天抽查 · 进度自动存在本机浏览器</span></h1>
  <div class="bar" id="subjects"></div>
  <div class="mgr" id="subj-mgr" style="display:none">
    <b>自定义科目：</b><span id="mgr-chips"></span>
    <input id="new-subject" maxlength="10" placeholder="输入新科目名（如 物理）" onkeydown="if(event.key==='Enter'){event.preventDefault();addSubject()}">
    <button onclick="addSubject()">+ 添加科目</button>
    <button onclick="resetSubjects()">恢复默认科目</button>
    <span class="mgr-note">提示：科目可任意增删；库里已有卡片的科目会始终保留显示，不会丢错题。</span>
  </div>
  <div class="bar" id="views"></div>
  <div class="bar">
    <input type="search" id="q" placeholder="搜索标题 / 题干文字 / 标签 / 科目" oninput="render()">
    <button id="btn-all-eye" onclick="toggleAllEye()">全部显示答案</button>
    <button onclick="startWeeklyQuiz()" style="border-color:#93c5fd;background:#eff6ff">随机抽 5 道已掌握</button>
    <button onclick="exportBackup()">备份进度</button>
    <button onclick="document.getElementById('imp-file').click()">恢复进度</button>
    <input type="file" id="imp-file" accept=".json" style="display:none" onchange="importBackup(event)">
    <button onclick="exportMd()">导出 Markdown</button>
    <button onclick="window.print()" title="打印时自动隐藏所有答案">打印纯题卷</button>
  </div>
  <div class="stats" id="stats"></div>
  <div class="tip" id="tip"></div>
</header>
<main id="main"></main>
<div id="toast"></div>
<div id="lightbox" onclick="if(event.target.id==='lightbox')closeLb()">
  <img id="lbimg" src="">
  <button class="nav" style="left:12px" onclick="stepLb(-1)">‹</button>
  <button class="nav" style="right:12px" onclick="stepLb(1)">›</button>
</div>
<script>
const DATA = __DATA__;
let curSubject='全部', curView='today', lbList=[], lbIdx=0;
let quizIds=[];
const ansOpen=new Set();
const RKEY='cuoti_review_v2', OLDKEY='cuoti_status_v1';
const DEFAULT_SUBJECTS=['语文','数学','英语','日语','政治','历史','地理'];
const SUBJECT_COLORS={'语文':'#dc2626','数学':'#2563eb','英语':'#7c3aed','日语':'#db2777','政治':'#ea580c','历史':'#92400e','地理':'#16a34a'};
const SUBJECT_PALETTE=['#0891b2','#c026d3','#ca8a04','#0d9488','#4f46e5','#e11d48','#65a30d','#7c3aed','#b45309','#0369a1'];
const SKEY_SUBJ='cuoti_subjects_v1';
function getCustomSubjects(){
  try{
    const raw=localStorage.getItem(SKEY_SUBJ);
    if(raw===null)return DEFAULT_SUBJECTS.slice();
    const a=JSON.parse(raw);
    if(Array.isArray(a))return a.filter(x=>typeof x==='string'&&x.trim()).map(x=>x.trim());
  }catch(e){}
  return DEFAULT_SUBJECTS.slice();
}
function saveCustomSubjects(arr){try{localStorage.setItem(SKEY_SUBJ,JSON.stringify(arr))}catch(e){}}
function colorOf(sub){
  if(SUBJECT_COLORS[sub])return SUBJECT_COLORS[sub];
  let h=0;for(const ch of String(sub))h=(h*31+ch.codePointAt(0))>>>0;
  return SUBJECT_PALETTE[h%SUBJECT_PALETTE.length];
}

function pad2(n){return String(n).padStart(2,'0')}
function todayStr(){const d=new Date();return d.getFullYear()+'-'+pad2(d.getMonth()+1)+'-'+pad2(d.getDate())}
function addDays(ds,n){const p=ds.split('-').map(Number);const d=new Date(p[0],p[1]-1,p[2]+n);return d.getFullYear()+'-'+pad2(d.getMonth()+1)+'-'+pad2(d.getDate())}
function fmtDue(ds){const t=todayStr();if(ds<=t)return '<span class="due-today">今天到期（可做）</span>';return '<span class="due-future">下次重做：'+ds.slice(5).replace('-','月')+'日</span>'}

function getR(){try{return JSON.parse(localStorage.getItem(RKEY)||'{}')}catch(e){return{}}}
function saveR(r){localStorage.setItem(RKEY,JSON.stringify(r))}
function getOld(){try{return JSON.parse(localStorage.getItem(OLDKEY)||'{}')}catch(e){return{}}}
function getRec(c){
  const r=getR();
  if(r[c.id])return r[c.id];
  const old=getOld();
  if(old[c.id]==='mastered')return {n:3,due:addDays(todayStr(),7),last:todayStr()};
  const cd=(c.created||todayStr()).slice(0,10);
  return {n:0,due:cd,last:null};
}
function setRec(id,rec){
  const r=getR();r[id]=rec;saveR(r);
  const old=getOld();
  if(rec.n>=3)old[id]='mastered';else delete old[id];
  localStorage.setItem(OLDKEY,JSON.stringify(old));
}
function isGrad(rec){return rec.n>=3}
function passCard(id){
  const c=DATA.cards.find(x=>x.id===id);if(!c)return;
  const rec=getRec(c);
  rec.last=todayStr();
  if(rec.n>=3){
    rec.n=3;rec.due=addDays(todayStr(),7);
    toast('抽查通过！7 天后再来抽查它');
  }else{
    rec.n+=1;
    if(rec.n===1){rec.due=addDays(todayStr(),3);toast('第 1 次做对！3 天后做第 2 次');}
    else if(rec.n===2){rec.due=addDays(todayStr(),7);toast('第 2 次做对！7 天后做第 3 次即可毕业');}
    else{rec.n=3;rec.due=addDays(todayStr(),7);toast('三次全对，正式毕业进已掌握！');}
  }
  quizIds=quizIds.filter(x=>x!==id);
  ansOpen.delete(id);
  setRec(id,rec);render();
}
function failCard(id){
  const c=DATA.cards.find(x=>x.id===id);if(!c)return;
  const rec=getRec(c);
  if(rec.n>=3){rec.n=1;toast('抽查翻车，已打回待复习（已为你保留 1 格进度，再对 2 次毕业）');}
  else{toast('没关系，已安排明天重做这张');}
  rec.due=addDays(todayStr(),1);
  quizIds=quizIds.filter(x=>x!==id);
  ansOpen.delete(id);
  setRec(id,rec);render();
}
function dueNow(id){
  const c=DATA.cards.find(x=>x.id===id);if(!c)return;
  const rec=getRec(c);rec.due=todayStr();setRec(id,rec);
  if(rec.n<3){curView='today';syncViewBtns();}
  render();toast('已把这张卡放进「今日到期」，现在就能做');
}
function toggleEye(id){
  const c=DATA.cards.find(x=>x.id===id);if(!c)return;
  const box=document.getElementById('ansbox-'+id);
  const btn=document.getElementById('eyebtn-'+id);
  if(!box||!btn)return;
  const notes=(c.note||[]).filter(Boolean);
  if(ansOpen.has(id)){
    ansOpen.delete(id);
    box.classList.remove('open');
    btn.classList.remove('open');
    btn.innerHTML=eyeSvg(false)+'<span>显示答案 / 解析</span>';
    document.getElementById('ansbody-'+id).innerHTML='';
  }else{
    ansOpen.add(id);
    box.classList.add('open');
    btn.classList.add('open');
    btn.innerHTML=eyeSvg(true)+'<span>隐藏答案 / 解析</span>';
    const html=notes.length?notes.map(n=>'<pre>'+esc(n)+'</pre>').join(''):'<pre style="color:#6b7280">这张卡还没写文字解析，请对照图片或问丽酱</pre>';
    document.getElementById('ansbody-'+id).innerHTML=html;
  }
}
function hideAllAnswers(){
  ansOpen.clear();
  DATA.cards.forEach(c=>{
    const box=document.getElementById('ansbox-'+c.id);
    const btn=document.getElementById('eyebtn-'+c.id);
    const body=document.getElementById('ansbody-'+c.id);
    if(box&&btn&&body){box.classList.remove('open');btn.classList.remove('open');btn.innerHTML=eyeSvg(false)+'<span>显示答案 / 解析</span>';body.innerHTML='';}
  });
  document.getElementById('btn-all-eye').textContent='全部显示答案';
}
function toggleAllEye(){
  if(ansOpen.size>0){hideAllAnswers();}
  else{
    document.getElementById('btn-all-eye').textContent='全部隐藏答案';
    DATA.cards.forEach(c=>{
      if(!ansOpen.has(c.id))toggleEye(c.id);
    });
  }
}
function startWeeklyQuiz(){
  const grads=DATA.cards.filter(c=>isGrad(getRec(c)));
  if(!grads.length){toast('目前还没有已毕业的错题（独立做对 3 次即可毕业），先做今日到期吧');curView='today';syncViewBtns();render();return}
  const pool=grads.map(c=>c.id);
  for(let i=pool.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));const t=pool[i];pool[i]=pool[j];pool[j]=t;}
  quizIds=pool.slice(0,5);
  curView='quiz';syncViewBtns();render();
  toast('已随机抽 '+quizIds.length+' 道已掌握错题，遮住答案重做！');
}
function subjectList(){
  const m={};DATA.cards.forEach(c=>{const s=c.subject||'未分类';m[s]=(m[s]||0)+1});
  const custom=getCustomSubjects().filter(s=>s&&s!=='全部'&&s!=='未分类');
  const extra=Object.keys(m).filter(k=>k!=='未分类'&&!custom.includes(k)).sort((a,b)=>a.localeCompare(b,'zh'));
  const keys=[...custom,...extra];
  if(m['未分类']&&!keys.includes('未分类'))keys.push('未分类');
  const res={};keys.forEach(k=>res[k]=m[k]||0);
  return {m:res,keys};
}
function renderSubjects(){
  const {m,keys}=subjectList();
  const all=['全部',...keys];
  const cnt=k=>k==='全部'?DATA.cards.length:m[k];
  let html=all.map(k=>{
    const col=k==='全部'?'#64748b':colorOf(k);
    return '<button class="'+(k===curSubject?'on':'')+'" onclick="setSubject('+JSON.stringify(k)+')"><span class="dot" style="background:'+(k===curSubject?'#fff':col)+'"></span>'+esc(k)+' <span class="cnt">'+cnt(k)+'</span></button>';
  }).join('');
  html+='<button class="mgr-btn" onclick="toggleSubjectMgr()">⚙ 管理科目</button>';
  document.getElementById('subjects').innerHTML=html;
}
function toggleSubjectMgr(){
  const box=document.getElementById('subj-mgr');
  const show=box.style.display==='none';
  box.style.display=show?'flex':'none';
  if(show)renderMgr();
}
function renderMgr(){
  const chips=document.getElementById('mgr-chips');
  if(!chips)return;
  const cur=subjectList();
  chips.innerHTML=cur.keys.map(k=>'<span class="chip">'+esc(k)+(cur.m[k]>0?'('+cur.m[k]+')':'')+'<button title="删除该科目" onclick="delSubject('+JSON.stringify(k)+')">×</button></span>').join('')||'<span class="mgr-note">（暂无科目，请在右侧输入框添加）</span>';
}
function addSubject(){
  const inp=document.getElementById('new-subject');
  const name=inp.value.trim();
  if(!name){toast('先输入科目名再点添加');return}
  if(name==='全部'||name==='未分类'){toast('这个名称是保留字，换一个吧');return}
  if(name.length>10){toast('科目名最多 10 个字');return}
  const arr=getCustomSubjects();
  if(arr.includes(name)||subjectList().keys.includes(name)){toast('这个科目已经在列表里了');return}
  arr.push(name);saveCustomSubjects(arr);
  inp.value='';
  renderSubjects();renderMgr();render();
  toast('已添加科目：'+name+'（可继续点它筛选/归档）');
}
function delSubject(name){
  const arr=getCustomSubjects();
  const idx=arr.indexOf(name);
  const hasCards=(subjectList().m[name]||0)>0;
  if(idx<0){
    if(hasCards){toast('「'+name+'」库里还有卡片，已保留显示（避免找不到错题）');return}
    return;
  }
  arr.splice(idx,1);saveCustomSubjects(arr);
  if(curSubject===name)curSubject='全部';
  renderSubjects();renderMgr();render();
  if(hasCards)toast('已从自定义列表移除，但「'+name+'」还有 '+subjectList().m[name]+' 张卡，仍保留显示');
  else toast('已删除科目：'+name);
}
function resetSubjects(){
  try{localStorage.removeItem(SKEY_SUBJ)}catch(e){}
  if(getCustomSubjects().indexOf(curSubject)<0&&curSubject!=='全部')curSubject='全部';
  renderSubjects();renderMgr();render();
  toast('已恢复默认科目（语文/数学/英语/日语/政治/历史/地理）');
}
function setSubject(s){curSubject=s;renderSubjects();render()}
function setView(v){curView=v;if(v!=='quiz')quizIds=[];syncViewBtns();render()}
function syncViewBtns(){
  document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',b.dataset.view===curView));
}
function counts(){
  let dueToday=0,todo=0,grad=0,gradDue=0;const t=todayStr();
  DATA.cards.forEach(c=>{
    if(curSubject!=='全部'&&c.subject!==curSubject)return;
    const r=getRec(c);
    if(isGrad(r)){grad++;if(r.due<=t)gradDue++;}
    else{todo++;if(r.due<=t)dueToday++;}
  });
  return {dueToday,todo,grad,gradDue};
}
function renderViews(){
  const c=counts();
  const vs=[['today','今日到期',c.dueToday],['todo','待复习全部',c.todo],['quiz','每7天抽查',c.gradDue],['done','已毕业',c.grad],['all','全部卡片',null]];
  document.getElementById('views').innerHTML=vs.map(([k,label,n])=>
    '<button data-view="'+k+'" class="'+(k===curView?'on':'')+'" onclick="setView(\''+k+'\')">'+label+(n!==null?' <span class="cnt">'+n+'</span>':'')+'</button>'
  ).join('');
}
function matchesQ(c,q){
  if(!q)return true;
  return (c.title+' '+(c.question||'')+' '+(c.tags||[]).join(' ')+' '+c.subject).toLowerCase().includes(q);
}
function filtered(){
  const q=document.getElementById('q').value.trim().toLowerCase();const t=todayStr();
  let list=DATA.cards.filter(c=>{
    if(curSubject!=='全部'&&c.subject!==curSubject)return false;
    if(!matchesQ(c,q))return false;
    const r=getRec(c);
    if(curView==='today')return !isGrad(r)&&r.due<=t;
    if(curView==='todo')return !isGrad(r);
    if(curView==='done')return isGrad(r);
    if(curView==='quiz'){
      if(quizIds.length)return quizIds.includes(c.id);
      return isGrad(r)&&r.due<=t;
    }
    return true;
  });
  if(curView==='quiz'&&quizIds.length){
    list.sort((a,b)=>quizIds.indexOf(a.id)-quizIds.indexOf(b.id));
  }else{
    list.sort((a,b)=>getRec(a).due.localeCompare(getRec(b).due));
  }
  return list;
}
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':String(s);return d.innerHTML}
function eyeSvg(open){
  if(open)return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/><line x1="3" y1="3" x2="21" y2="21"/></svg>';
}
const TIPS={
  today:'流程：先拿白纸遮住屏幕独立做 → 做完点下面「小眼睛」对答案 → 按真实情况点「独立做对」或「做错了」。建议每天最多 8 张，状态差做 3 张就算达标，欠债不补做。',
  todo:'这里列出所有还没毕业的错题（三道杠没满）。已满 3 次且毕业的不在这里。点「今天重做」可以把任何一张提前拉进今日到期列表。',
  quiz:'每 7 天抽查已毕业错题：列表默认显示「满 7 天到期」的毕业卡；也可点右上角「随机抽 5 道已掌握」随机抽 5 道自测。抽查做错会自动打回待复习！',
  done:'三道杠全满（独立做对 3 次）的毕业错题都在这里。它们每 7 天会进入一次「每7天抽查」列表。',
  all:'全部卡片总览。答案默认全部隐藏，想核对时点每张卡的「小眼睛」。'
};
function render(){
  renderViews();
  const c=counts();
  document.getElementById('stats').innerHTML='<span>总卡数 <b>'+DATA.cards.length+'</b></span><span>今日到期 <b style="color:#dc2626">'+c.dueToday+'</b></span><span>待复习 <b>'+c.todo+'</b></span><span>已毕业 <b style="color:#16a34a">'+c.grad+'</b></span><span>满7天待抽查 <b style="color:#d97706">'+c.gradDue+'</b></span>';
  document.getElementById('tip').textContent=(curView==='quiz'&&quizIds.length)?('当前为随机抽查队列：共 '+quizIds.length+' 道已抽题目（做完一道会自动从队列移除）。'+TIPS.quiz):TIPS[curView];
  const list=filtered();
  const main=document.getElementById('main');
  if(!list.length){
    const subjEmpty=curSubject!=='全部'&&DATA.cards.filter(c=>c.subject===curSubject).length===0;
    const msg=subjEmpty?'「'+curSubject+'」科目下还没有错题。以后归档该科错题会自动出现在这里。':(curView==='today'?'今日没有到期的错题！去休息，或者到「待复习全部」里挑几道提前做。':curView==='quiz'?'当前没有待抽查的毕业错题。点右上角「随机抽 5 道已掌握」可随时自测。':'这个分类下暂时没有错题。');
    main.innerHTML='<div class="empty">'+msg+'</div>';return;
  }
  main.innerHTML=list.map(c=>{
    const rec=getRec(c);const grad=isGrad(rec);
    const col=colorOf(c.subject);
    const bars='▮'.repeat(Math.min(rec.n,3))+'▯'.repeat(Math.max(0,3-Math.min(rec.n,3)));
    const tags=(c.tags||[]).map(t=>'<span class="tag">'+esc(t)+'</span>').join('');
    const imgs=(c.images||[]).map((p,i)=>'<img src="'+esc(p)+'" loading="lazy" onclick=\'openLb('+JSON.stringify(c.images)+','+i+')\'>').join('');
    const open=ansOpen.has(c.id);
    const notes=(c.note||[]).filter(Boolean);
    const ansHtml=open?(notes.length?notes.map(n=>'<pre>'+esc(n)+'</pre>').join(''):''):'';
    const progText=grad?'✓ 已毕业（满 7 天抽查）':('三道杠进度 '+bars+' · 已做对 '+rec.n+'/3 次');
    return '<div class="card'+(grad?' mastered':'')+'" data-cid="'+esc(c.id)+'">'
      +'<div class="top"><div class="title"><span class="badge" style="background:'+col+'">'+esc(c.subject)+'</span>'+esc(c.title)+'</div><span class="meta">'+esc((c.created||'').slice(0,10))+'</span></div>'
      +'<div class="prog"><b>'+progText+'</b><span>·</span><span>'+(grad?fmtDue(rec.due):fmtDue(rec.due))+'</span></div>'
      +'<div class="imgs">'+imgs+'</div>'
      +(c.question?'<pre>'+esc(c.question)+'</pre>':'')
      +'<div class="ans-box'+(open?' open':'')+'" id="ansbox-'+esc(c.id)+'">'
      +'<button class="btn-eye'+(open?' open':'')+'" id="eyebtn-'+esc(c.id)+'" onclick="toggleEye(\''+c.id+'\')">'+eyeSvg(open)+'<span>'+(open?'隐藏答案 / 解析':'显示答案 / 解析')+'</span></button>'
      +'<div class="ans-body" id="ansbody-'+esc(c.id)+'">'+ansHtml+'</div>'
      +'</div>'
      +'<div>'+tags+'</div>'
      +'<div class="acts">'
      +'<button class="btn-pass" onclick="passCard(\''+c.id+'\')">✔ 独立做对'+(grad?'（重置7天）':'（+1次）')+'</button>'
      +'<button class="btn-fail" onclick="failCard(\''+c.id+'\')">✘ 做错了</button>'
      +'<button class="btn-now" onclick="dueNow(\''+c.id+'\')">今天重做</button>'
      +'</div></div>';
  }).join('');
}
let toastTimer=null;
function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.style.display='block';clearTimeout(toastTimer);toastTimer=setTimeout(()=>{t.style.display='none'},2800)}
function openLb(imgs,i){lbList=imgs;lbIdx=i;document.getElementById('lbimg').src=imgs[i];document.getElementById('lightbox').style.display='flex'}
function closeLb(){document.getElementById('lightbox').style.display='none'}
function stepLb(d){if(!lbList.length)return;lbIdx=(lbIdx+d+lbList.length)%lbList.length;document.getElementById('lbimg').src=lbList[lbIdx]}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeLb();if(e.key==='ArrowLeft')stepLb(-1);if(e.key==='ArrowRight')stepLb(1)});
function download(obj,name,type){
  const blob=new Blob([typeof obj==='string'?obj:JSON.stringify(obj,null,2)],{type:type});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
}
function exportBackup(){
  download({review:getR(),old:getOld(),exportedAt:todayStr()},'错题本复习进度备份-'+todayStr()+'.json','application/json');
  toast('进度备份文件已下载（换浏览器或清缓存后可恢复）');
}
function importBackup(ev){
  const f=ev.target.files[0];if(!f)return;
  const rd=new FileReader();
  rd.onload=()=>{
    try{
      const o=JSON.parse(rd.result);
      if(o.review){saveR(o.review);localStorage.setItem(OLDKEY,JSON.stringify(o.old||{}));}
      else if(typeof o==='object'){saveR(o);}
      else throw new Error('bad format');
      render();toast('复习进度恢复成功！');
    }catch(e){toast('备份文件格式不对，恢复失败');}
  };
  rd.readAsText(f);ev.target.value='';
}
function exportMd(){
  const list=filtered();
  const lines=['# 错题汇总 ('+new Date().toLocaleString()+')',''];
  list.forEach((c,i)=>{lines.push('## '+(i+1)+'. ['+c.subject+'] '+c.title,'');lines.push('标签：'+(c.tags||[]).join('、'),'');if(c.question)lines.push(c.question,'');(c.note||[]).filter(Boolean).forEach(n=>lines.push(n,''));c.images.forEach(p=>lines.push('![]('+p+')'));lines.push('---','')});
  download(lines.join('\n'),'错题汇总.md','text/markdown;charset=utf-8');
}
renderSubjects();render();
</script>
</body>
</html>
"""
    return tpl.replace("__DATA__", payload)


def write_outputs(root: Path, store):
    (root / "data" / "cards.json").write_text(
        json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (root / "错题桌面.html").write_text(build_html(store), encoding="utf-8")


def default_notebook_dir() -> Path:
    """桌面/错题本：Windows 用系统接口定位桌面（兼容 OneDrive 桌面重定向），其他系统取 ~/Desktop。"""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            CSIDL_DESKTOPDIRECTORY = 0x0010
            if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_DESKTOPDIRECTORY, None, 0, buf) == 0 and buf.value:
                return Path(buf.value) / "错题本"
        except Exception:
            pass
    return Path.home() / "Desktop" / "错题本"


def main():
    ap = argparse.ArgumentParser(description="错题归档：原图落盘 + SHA-256 去重 + 重建 HTML 看板")
    default_root = os.environ.get("CUOTI_HOME") or str(default_notebook_dir())
    ap.add_argument("--root", default=default_root, help="错题本目录；优先级 --root > 环境变量 CUOTI_HOME > 桌面/错题本（兼容本技能 tools/ 子目录布局）")
    ap.add_argument("--images", nargs="+", default=[])
    ap.add_argument("--subject", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--question", default="")
    ap.add_argument("--note", action="append", default=[])
    ap.add_argument("--tags", default="")
    ap.add_argument("--card-id", default="")
    ap.add_argument("--init", action="store_true")
    args = ap.parse_args()

    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    store, _ = load_store(root)

    if args.init and not args.images:
        write_outputs(root, store)
        print(json.dumps({"ok": True, "init": True, "total_cards": len(store["cards"])}))
        return

    existing_hashes = {}
    for c in store["cards"]:
        for h in c.get("hashes", []):
            existing_hashes[h] = c["id"]

    target_card = None
    if args.card_id:
        target_card = next((c for c in store["cards"] if c["id"] == args.card_id), None)
        if target_card is None:
            print(json.dumps({"ok": False, "error": f"card-id not found: {args.card_id}"}))
            sys.exit(2)

    added, skipped, missing = [], [], []
    for img_s in args.images:
        p = Path(img_s)
        if not p.exists() or not p.is_file():
            missing.append(str(p))
            continue
        h = sha256_of(p)
        if h in existing_hashes:
            skipped.append(str(p))
            continue
        if target_card is None:
            cid = unique_id(store)
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            target_card = {
                "id": cid,
                "subject": args.subject or "未分类",
                "title": args.title or f"{args.subject or '未分类'}错题 {cid[:8]}",
                "question": args.question,
                "note": [n for n in args.note if n],
                "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
                "images": [],
                "hashes": [],
                "created": now,
            }
            store["cards"].insert(0, target_card)
        else:
            if args.subject:
                target_card["subject"] = args.subject
            if args.title:
                target_card["title"] = args.title
            if args.question:
                target_card["question"] = (target_card.get("question", "") + "\n" + args.question).strip()
            for n in args.note:
                if n and n not in target_card["note"]:
                    target_card["note"].append(n)
            for t in [t.strip() for t in args.tags.split(",") if t.strip()]:
                if t not in target_card["tags"]:
                    target_card["tags"].append(t)

        ext = p.suffix.lower() if p.suffix.lower() in IMG_EXTS else ".jpg"
        dest_name = f"{target_card['id']}_{len(target_card['images']) + 1}{ext}"
        dest = root / "images" / dest_name
        if p.resolve() != dest.resolve():
            shutil.copy2(p, dest)
        rel = f"images/{dest_name}"
        target_card["images"].append(rel)
        target_card["hashes"].append(h)
        existing_hashes[h] = target_card["id"]
        added.append(rel)

    write_outputs(root, store)
    print(json.dumps({
        "ok": True,
        "card_id": target_card["id"] if target_card else None,
        "added": added,
        "skipped_duplicates": len(skipped),
        "missing": missing,
        "total_cards": len(store["cards"]),
        "html": str(root / "错题桌面.html"),
    }, ensure_ascii=True))


if __name__ == "__main__":
    main()
