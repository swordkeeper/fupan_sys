#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把问题清单与每日陈述 Markdown 解析成自包含单文件 HTML 看板。

用法：python scripts/build_gallery.py
输出：复盘看板.html（项目根目录）
不写入任何示例数据，内容全部来自真实记录文件。
"""
import json
import os
import re
import sys
from pathlib import Path

from highlight import extract_keywords


def _find_root() -> Path:
    """项目根：命令行 --root > 环境变量 FUPAN_ROOT > 自动探测 > E:/fupan_sys。"""
    if "--root" in sys.argv:
        i = sys.argv.index("--root")
        if i + 1 < len(sys.argv):
            return Path(sys.argv[i + 1])
    env = os.environ.get("FUPAN_ROOT")
    if env:
        return Path(env)
    here = Path(__file__).resolve().parent
    for candidate in (here.parent, here):
        if (candidate / "问题记录").exists():
            return candidate
    return Path("E:/fupan_sys")


ROOT = _find_root()
Q_FILE = ROOT / "问题记录" / "问题清单.md"
D_DIR = ROOT / "每日陈述"
OUT = ROOT / "复盘看板.html"

QUESTION_RE = re.compile(r"^###\s+Q(\d+)\s*[·\-]\s*(\d{4}-\d{2}-\d{2})\s*$")
DAILY_FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\.md$")
ENTRY_RE = re.compile(r"^##\s+第\s*\d+\s*条\s*[·\-]\s*(\d{1,2}:\d{2})\s*$")


def strip_bullet(line: str) -> str:
    s = line.strip()
    return re.sub(r"^-\s+", "", s).strip() if s.startswith("- ") else s


def parse_questions() -> list[dict]:
    if not Q_FILE.exists():
        return []
    items, cur = [], None
    for line in Q_FILE.read_text(encoding="utf-8").splitlines():
        m = QUESTION_RE.match(line.strip())
        if m:
            cur = {"id": "Q" + m.group(1), "date": m.group(2), "lines": []}
            items.append(cur)
            continue
        if cur is None:
            continue
        s = line.strip()
        if not s or s.startswith("#") or s == "---" or s.startswith(">"):
            continue
        if s.startswith("-"):
            cur["lines"].append(strip_bullet(s))
    for it in items:
        it["text"] = "\n".join(it["lines"]).strip()
        del it["lines"]
    return [it for it in items if it["text"]]


def parse_daily() -> list[dict]:
    days = []
    if not D_DIR.exists():
        return days
    for path in sorted(D_DIR.rglob("*.md")):
        if path.name == "README.md":
            continue
        fm = DAILY_FILE_RE.match(path.name)
        if not fm:
            continue
        date = path.stem
        entries, cur = [], None
        for line in path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            em = ENTRY_RE.match(s)
            if em:
                cur = {"time": em.group(1), "lines": []}
                entries.append(cur)
                continue
            if cur is None:
                continue
            if not s or s.startswith("#") or s == "---" or s.startswith(">"):
                continue
            if s.startswith("-"):
                cur["lines"].append(strip_bullet(s))
        cleaned = []
        for e in entries:
            text = "\n".join(e["lines"]).strip()
            if text:
                cleaned.append({"time": e["time"], "text": text})
        if cleaned:
            days.append({"date": date, "entries": cleaned})
    days.sort(key=lambda d: d["date"], reverse=True)
    return days


def main():
    questions = parse_questions()
    daily = parse_daily()
    # 用 highlight 程序为每条记录提取关键词，随数据一起写入页面
    for q in questions:
        q["keywords"] = extract_keywords(q["text"])
    for d in daily:
        for entry in d["entries"]:
            entry["keywords"] = extract_keywords(entry["text"])
    payload = {
        "questions": questions,
        "daily": daily,
        "stats": {
            "questions": len(questions),
            "days": len(daily),
            "notes": sum(len(d["entries"]) for d in daily),
            "keywords": sum(len(q["keywords"]) for q in questions)
                        + sum(len(e["keywords"]) for d in daily for e in d["entries"]),
        },
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("/*__DATA__*/", data_json)
    OUT.write_text(html, encoding="utf-8")
    print(f"OK -> {OUT}")
    print(f"questions={len(questions)} days={len(daily)} "
          f"notes={payload['stats']['notes']} keywords={payload['stats']['keywords']}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>复盘系统 · 记录看板</title>
<style>
  :root{
    --bg:#0b0e14; --panel:rgba(255,255,255,.045); --line:rgba(255,255,255,.09);
    --txt:#e8ebf2; --sub:#949cb0; --accent:#6c8cff; --q:#ff7a9c; --d:#4dd4ac;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{
    min-height:100vh;background:
      radial-gradient(900px 500px at 12% -8%,rgba(108,140,255,.16),transparent 60%),
      radial-gradient(800px 500px at 100% 0%,rgba(77,212,172,.10),transparent 55%),
      var(--bg);
    color:var(--txt);font-family:system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
    padding:48px 20px 80px;line-height:1.65;
  }
  .wrap{max-width:920px;margin:0 auto}
  header{margin-bottom:28px}
  .brand{display:flex;align-items:center;gap:12px;margin-bottom:10px}
  .dot{width:11px;height:11px;border-radius:50%;background:var(--accent);box-shadow:0 0 20px var(--accent)}
  h1{font-size:26px;font-weight:650;letter-spacing:.5px}
  .sub{color:var(--sub);font-size:13px}
  .stats{display:flex;gap:12px;margin-top:20px;flex-wrap:wrap}
  .stat{
    background:var(--panel);border:1px solid var(--line);border-radius:14px;
    padding:14px 20px;min-width:118px;backdrop-filter:blur(8px);
  }
  .stat b{display:block;font-size:24px;font-weight:650}
  .stat span{color:var(--sub);font-size:12px}
  .tabs{display:flex;gap:8px;margin:26px 0 20px;border-bottom:1px solid var(--line)}
  .tab{
    appearance:none;background:none;border:0;border-bottom:2px solid transparent;
    color:var(--sub);font:inherit;font-size:15px;font-weight:550;
    padding:12px 18px;cursor:pointer;transition:.18s;display:flex;align-items:center;gap:8px;
  }
  .tab:hover{color:var(--txt)}
  .tab.active{color:var(--txt);border-bottom-color:var(--accent)}
  .badge{background:var(--line);border-radius:20px;padding:1px 8px;font-size:12px;color:var(--sub)}
  .tab.active .badge{background:rgba(108,140,255,.2);color:#b9c8ff}
  .panel{display:none;animation:fade .28s ease}
  .panel.active{display:block}
  @keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  .card{
    background:var(--panel);border:1px solid var(--line);border-radius:16px;
    padding:20px 22px;margin-bottom:14px;backdrop-filter:blur(8px);transition:.18s;
  }
  .card:hover{border-color:rgba(255,255,255,.2);transform:translateY(-1px)}
  .q-head,.d-head{display:flex;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap}
  .qid{font-family:ui-monospace,Consolas,monospace;font-size:13px;font-weight:700;color:var(--q)}
  .date{font-size:12px;color:var(--sub)}
  .text{white-space:pre-wrap;word-break:break-word;font-size:15px;line-height:1.9}
  .kw{padding:1px 5px;border-radius:6px;font-weight:750;margin:0 1px}
  .kw-emphasis{color:#ff5c7a;background:rgba(255,92,122,.14);box-shadow:inset 0 -1px 0 rgba(255,92,122,.5)}
  .kw-number{color:#ffcb6b;background:rgba(255,203,107,.13)}
  .kw-domain{color:#82d2ff;background:rgba(130,210,255,.12)}
  .legend{display:flex;gap:14px;flex-wrap:wrap;margin-top:16px;font-size:12px;color:var(--sub)}
  .legend .kw{font-size:11px;font-weight:700}
  .daygroup{margin-bottom:30px}
  .daytitle{
    display:flex;align-items:center;gap:12px;font-size:17px;font-weight:600;
    margin:0 0 14px;color:var(--d);
  }
  .daytitle::after{content:"";flex:1;height:1px;background:var(--line)}
  .entry{border-left:2px solid rgba(77,212,172,.45);padding-left:16px;margin:0 0 16px 4px}
  .etime{font-size:12px;color:var(--sub);font-family:ui-monospace,Consolas,monospace;margin-bottom:4px}
  .empty{
    text-align:center;padding:64px 20px;color:var(--sub);
    border:1px dashed var(--line);border-radius:16px;
  }
  .empty .big{font-size:34px;margin-bottom:12px;opacity:.5}
  .empty p{font-size:14px}
  .hint{margin-top:6px;font-size:12px;opacity:.7}
  footer{margin-top:40px;text-align:center;color:var(--sub);font-size:11px;opacity:.6}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand"><span class="dot"></span><h1>复盘系统 · 记录看板</h1></div>
    <div class="sub">问题与每日陈述，一处浏览 · 数据来自本地记录文件</div>
    <div class="stats" id="stats"></div>
    <div class="legend" id="legend">
      <span>关键信息：</span>
      <span><span class="kw kw-emphasis">强调</span> 重点/注意</span>
      <span><span class="kw kw-number">120亿</span> 数字金额</span>
      <span><span class="kw kw-domain">量能</span> 领域术语</span>
    </div>
  </header>

  <div class="tabs" role="tablist">
    <button class="tab active" data-t="q" role="tab">问题清单 <span class="badge" id="bq">0</span></button>
    <button class="tab" data-t="d" role="tab">每日陈述 <span class="badge" id="bd">0</span></button>
  </div>

  <section class="panel active" id="p-q" role="tabpanel"></section>
  <section class="panel" id="p-d" role="tabpanel"></section>

  <footer>由 scripts/build_gallery.py 生成 · 关键信息由 scripts/highlight.py 提取 · 记录变更后重新运行即可刷新</footer>
</div>

<script>
const DATA = /*__DATA__*/;

function el(tag, cls, text){
  const n = document.createElement(tag);
  if(cls) n.className = cls;
  if(text !== undefined) n.textContent = text;
  return n;
}

function renderStats(){
  const box = document.getElementById('stats');
  const s = DATA.stats;
  [['问题', s.questions], ['记录天数', s.days], ['陈述条数', s.notes], ['关键信息', s.keywords]].forEach(([label, val])=>{
    const c = el('div','stat');
    c.appendChild(el('b','',String(val)));
    c.appendChild(el('span','',label));
    box.appendChild(c);
  });
  document.getElementById('bq').textContent = s.questions;
  document.getElementById('bd').textContent = s.notes;
}

// 安全渲染高亮：用 DOM 节点拼接，绝不拼 innerHTML，防止文本注入
function textWithKeywords(text, keywords){
  const box = el('div','text');
  if(!keywords || !keywords.length){ box.textContent = text; return box; }
  // 按长度降序，长词优先，避免短词抢先匹配子串
  const kws = keywords.filter(k=>k && k.term).slice().sort((a,b)=>b.term.length-a.term.length);
  let pos = 0;
  while(pos < text.length){
    let hit = null;
    for(const k of kws){
      const i = text.indexOf(k.term, pos);
      if(i === pos){ hit = k; break; }               // 从当前位置精确命中
    }
    if(!hit){
      // 没有词正好从 pos 开始，找最近的下一个命中，把中间普通文本先输出
      let next = text.length, nk = null;
      for(const k of kws){
        const i = text.indexOf(k.term, pos);
        if(i !== -1 && i < next){ next = i; nk = k; }
      }
      box.appendChild(document.createTextNode(text.slice(pos, next)));
      if(nk === null) break;
      hit = nk;
      pos = next;
    }
    const mk = el('mark','kw kw-' + hit.kind, hit.term);
    box.appendChild(mk);
    pos += hit.term.length;
  }
  return box;
}

function renderQuestions(){
  const box = document.getElementById('p-q');
  if(!DATA.questions.length){
    const e = el('div','empty');
    e.appendChild(el('div','big','◌'));
    e.appendChild(el('p','','还没有记录的问题'));
    e.appendChild(el('div','hint','说「记录问题：……」即可添加'));
    box.appendChild(e); return;
  }
  DATA.questions.forEach(q=>{
    const c = el('article','card');
    const h = el('div','q-head');
    h.appendChild(el('span','qid',q.id));
    h.appendChild(el('span','date',q.date));
    c.appendChild(h);
    c.appendChild(textWithKeywords(q.text, q.keywords));
    box.appendChild(c);
  });
}

function renderDaily(){
  const box = document.getElementById('p-d');
  if(!DATA.daily.length){
    const e = el('div','empty');
    e.appendChild(el('div','big','◌'));
    e.appendChild(el('p','','还没有每日陈述'));
    e.appendChild(el('div','hint','说「记录今日：……」即可添加'));
    box.appendChild(e); return;
  }
  DATA.daily.forEach(d=>{
    const g = el('div','daygroup');
    g.appendChild(el('h2','daytitle',d.date));
    d.entries.forEach(en=>{
      const item = el('div','entry');
      item.appendChild(el('div','etime',en.time));
      item.appendChild(textWithKeywords(en.text, en.keywords));
      g.appendChild(item);
    });
    box.appendChild(g);
  });
}

document.querySelectorAll('.tab').forEach(tab=>{
  tab.addEventListener('click',()=>{
    document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById('p-' + tab.dataset.t).classList.add('active');
  });
});

renderStats();
renderQuestions();
renderDaily();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
