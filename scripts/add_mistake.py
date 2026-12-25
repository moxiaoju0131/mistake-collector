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
:root{--bg:#f5f6f8;--card:#fff;--ink:#222;--muted:#777;--line:#e6e8ec;--accent:#2f6fed}
*{box-sizing:border-box}
body{margin:0;font-family:"Microsoft YaHei","Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 20px;z-index:10}
h1{margin:0 0 8px;font-size:20px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button{cursor:pointer;border:1px solid var(--line);background:#fff;border-radius:6px;padding:5px 11px;font-size:13px;color:var(--ink)}
button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
input[type=search]{flex:1;min-width:180px;max-width:360px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;font-size:14px}
.stats{font-size:12px;color:var(--muted);margin-top:6px}
main{padding:16px 20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:8px}
.card.mastered{opacity:.62}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.title{font-weight:600;font-size:15px}
.meta{font-size:12px;color:var(--muted)}
.badge{display:inline-block;background:#eef3ff;color:var(--accent);border-radius:4px;padding:1px 7px;font-size:12px;margin-right:6px}
.tag{display:inline-block;background:#f0f1f3;color:#555;border-radius:4px;padding:1px 6px;font-size:11px;margin:2px 4px 0 0}
.imgs{display:flex;flex-wrap:wrap;gap:6px}
.imgs img{height:150px;max-width:100%;object-fit:contain;border:1px solid var(--line);border-radius:6px;background:#fafafa;cursor:zoom-in}
pre{white-space:pre-wrap;word-break:break-word;font-family:inherit;font-size:13px;margin:4px 0;color:#444;background:#f8f9fb;padding:8px;border-radius:6px}
.empty{grid-column:1/-1;text-align:center;color:var(--muted);padding:60px 0}
#lightbox{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;z-index:100}
#lightbox img{max-width:92vw;max-height:88vh}
#lightbox .nav{position:absolute;top:50%;transform:translateY(-50%);font-size:24px;padding:14px 16px}
@media print{header .bar,.acts{display:none}header{position:static}.card{break-inside:avoid;opacity:1!important}}
</style>
</head>
<body>
<header>
  <h1>错题桌面</h1>
  <div class="bar" id="subjects"></div>
  <div class="bar" style="margin-top:6px">
    <button data-st="all" class="on" onclick="setStatus('all',this)">全部</button>
    <button data-st="review" onclick="setStatus('review',this)">待复习</button>
    <button data-st="mastered" onclick="setStatus('mastered',this)">已掌握</button>
    <input type="search" id="q" placeholder="搜索标题 / 题干 / 笔记 / 标签" oninput="render()">
    <button onclick="exportMd()">导出 Markdown</button>
    <button onclick="window.print()">打印</button>
  </div>
  <div class="stats" id="stats"></div>
</header>
<main id="main"></main>
<div id="lightbox" onclick="if(event.target.id==='lightbox')closeLb()">
  <img id="lbimg" src="">
  <button class="nav" style="left:12px" onclick="stepLb(-1)">‹</button>
  <button class="nav" style="right:12px" onclick="stepLb(1)">›</button>
</div>
<script>
const DATA = __DATA__;
let curSubject='全部', curStatus='all', lbList=[], lbIdx=0;
const SKEY='cuoti_status_v1';
function getSt(){try{return JSON.parse(localStorage.getItem(SKEY)||'{}')}catch(e){return{}}}
function setCardSt(id,v){const s=getSt();if(v==='review')delete s[id];else s[id]=v;localStorage.setItem(SKEY,JSON.stringify(s));render()}
function setStatus(st,btn){curStatus=st;document.querySelectorAll('[data-st]').forEach(b=>b.classList.toggle('on',b===btn));render()}
function subjects(){const m={};DATA.cards.forEach(c=>m[c.subject]=(m[c.subject]||0)+1);return m}
function renderSubjects(){
  const box=document.getElementById('subjects');const m=subjects();
  const all=[['全部',DATA.cards.length],...Object.entries(m).sort()];
  box.innerHTML=all.map(([k,n])=>`<button class="${k===curSubject?'on':''}" onclick="curSubject='${k.replace(/'/g,"\\'")}';renderSubjects();render()">${k} (${n})</button>`).join('');
}
function filtered(){
  const q=document.getElementById('q').value.trim().toLowerCase();const st=getSt();
  return DATA.cards.filter(c=>{
    if(curSubject!=='全部'&&c.subject!==curSubject)return false;
    const cs=st[c.id]==='mastered'?'mastered':'review';
    if(curStatus!=='all'&&cs!==curStatus)return false;
    if(!q)return true;
    return (c.title+' '+(c.question||'')+' '+(c.note||[]).join(' ')+' '+(c.tags||[]).join(' ')+' '+c.subject).toLowerCase().includes(q);
  });
}
function esc(s){const d=document.createElement('div');d.textContent=s||'';return d.innerHTML}
function render(){
  const st=getSt();const list=filtered();
  let mastered=0;Object.keys(st).forEach(k=>{if(st[k]==='mastered')mastered++});
  document.getElementById('stats').textContent=`共 ${DATA.cards.length} 题 · 当前显示 ${list.length} 题 · 已掌握 ${mastered} 题（掌握标记存在本浏览器本地）`;
  const main=document.getElementById('main');
  if(!list.length){main.innerHTML='<div class="empty">这里还没有错题。拍照发给 QwenWork 并说一句「错题」，就会自动出现在这里。</div>';return}
  main.innerHTML=list.map(c=>{
    const cs=st[c.id]==='mastered'?'mastered':'review';
    const imgs=c.images.map((p,i)=>`<img src="${esc(p)}" loading="lazy" onclick='openLb(${JSON.stringify(c.images)},${i})'>`).join('');
    const tags=(c.tags||[]).map(t=>`<span class="tag">${esc(t)}</span>`).join('');
    const note=(c.note||[]).filter(Boolean).length?`<pre>${esc((c.note||[]).filter(Boolean).join('\n'))}</pre>`:'';
    return `<div class="card ${cs}">
      <div class="top"><div class="title"><span class="badge">${esc(c.subject)}</span>${esc(c.title)}</div><span class="meta">${esc(c.created)}</span></div>
      <div class="imgs">${imgs}</div>
      ${c.question?`<pre>${esc(c.question)}</pre>`:''}
      ${note}
      <div>${tags}</div>
      <div class="acts"><button onclick="setCardSt('${c.id}',${cs==='mastered'?"'review'":"'mastered'"})">${cs==='mastered'?'标记为待复习':'标记已掌握'}</button></div>
    </div>`;
  }).join('');
}
function openLb(imgs,i){lbList=imgs;lbIdx=i;document.getElementById('lbimg').src=imgs[i];document.getElementById('lightbox').style.display='flex'}
function closeLb(){document.getElementById('lightbox').style.display='none'}
function stepLb(d){if(!lbList.length)return;lbIdx=(lbIdx+d+lbList.length)%lbList.length;document.getElementById('lbimg').src=lbList[lbIdx]}
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeLb();if(e.key==='ArrowLeft')stepLb(-1);if(e.key==='ArrowRight')stepLb(1)});
function exportMd(){
  const list=filtered();
  const lines=['# 错题汇总 ('+new Date().toLocaleString()+')',''];
  list.forEach((c,i)=>{lines.push(`## ${i+1}. [${c.subject}] ${c.title}`,'');lines.push('标签：'+(c.tags||[]).join('、'),'');if(c.question)lines.push(c.question,'');(c.note||[]).filter(Boolean).forEach(n=>lines.push(n,''));c.images.forEach(p=>lines.push(`![](${p})`));lines.push('---','')});
  const blob=new Blob([lines.join('\n')],{type:'text/markdown;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='错题汇总.md';a.click();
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
    ap.add_argument("--root", default=default_root, help="错题本目录；优先级 --root > 环境变量 CUOTI_HOME > 桌面/错题本")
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
