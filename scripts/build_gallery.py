#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把问题清单与每日陈述 Markdown 解析成自包含单文件 HTML 看板。

用法：python scripts/build_gallery.py            # 生成看板
      python scripts/build_gallery.py --keys     # 列出可标注的键
      python scripts/build_gallery.py --strict   # 有未标注记录则非零退出
输出：复盘看板.html（项目根目录）
重点高亮只来自专家标注：标注/问题标注.json（问题）与 标注/每日标注.json（每日陈述）；
两份分开存放，脚本只做渲染，不做关键词提取。
不写入任何示例数据，内容全部来自真实记录文件。
"""
import json
import os
import re
import sys
from pathlib import Path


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
Q_ANNO_FILE = ROOT / "标注" / "问题标注.json"
D_ANNO_FILE = ROOT / "标注" / "每日标注.json"
LEGACY_ANNO_FILE = ROOT / "标注" / "annotations.json"
OUT = ROOT / "复盘看板.html"

QUESTION_RE = re.compile(
    r"^###\s+Q(\d+)\s*[·\-]\s*(\d{4}-\d{2}-\d{2})(?:\s*[·\-]\s*([★☆]{1,5}))?\s*$")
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
            stars = (m.group(3) or "").count("★") or 3      # 未标注等级默认 3 星
            stars = max(1, min(5, stars))
            cur = {"id": "Q" + m.group(1), "date": m.group(2), "stars": stars, "lines": []}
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


def _load_records(path: Path) -> dict:
    """读一个标注文件，返回 {"键": {"spans": [...]}}。"""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {}
    if "records" in data:
        rec = data.get("records")
        return rec if isinstance(rec, dict) else {}
    return data


def load_annotations() -> dict:
    """读取专家标注。问题与每日陈述分两个文件存放，互不干扰。

    标注只存原文片段与级别，不含任何评论或改写。
        问题：标注/问题标注.json  {"records": {"Q001": {"spans": [...]}}}
        每日：标注/每日标注.json  {"records": {"2026-12-10|15:29": {"spans": [...]}}}
    旧版单文件 标注/annotations.json（questions/daily 两个键）仍可兼容读取。
    """
    questions = _load_records(Q_ANNO_FILE)
    daily = _load_records(D_ANNO_FILE)

    if LEGACY_ANNO_FILE.exists():
        legacy = _load_records(LEGACY_ANNO_FILE)
        if legacy:
            print("[提示] 检测到旧标注文件 标注/annotations.json，已兼容读取；"
                  "建议拆到 问题标注.json / 每日标注.json 后删除旧文件。", file=sys.stderr)
            questions.update(legacy.get("questions") or {})
            daily.update(legacy.get("daily") or {})

    return {"questions": questions, "daily": daily}


def daily_key(date: str, time: str) -> str:
    return f"{date}|{time}"


def apply_spans(text: str, spans: list, where: str, warn: list) -> list:
    """校验标注片段确实存在于原文中（防止标注漂移），返回可用于渲染的片段。"""
    out = []
    for sp in spans or []:
        term = (sp.get("t") or "").strip()
        if not term:
            continue
        if term not in text:
            warn.append(f"[标注失配] {where} 中找不到片段：{term!r}")
            continue
        out.append({"t": term, "level": "key" if sp.get("level") == "key" else "core"})
    return out


def main():
    if "--keys" in sys.argv:
        for q in parse_questions():
            print(f"questions  {q['id']}")
        for d in parse_daily():
            for i, e in enumerate(d["entries"], 1):
                print(f"daily      {daily_key(d['date'], e['time'])}  ({i})")
        return

    annotations = load_annotations()
    warn = []

    questions = parse_questions()
    for q in questions:
        q["spans"] = apply_spans(q["text"], annotations["questions"].get(q["id"], {}).get("spans"),
                                 q["id"], warn)
        q["annotated"] = bool(q["spans"])

    daily = parse_daily()
    for d in daily:
        for e in d["entries"]:
            key = daily_key(d["date"], e["time"])
            e["spans"] = apply_spans(e["text"], annotations["daily"].get(key, {}).get("spans"),
                                     key, warn)
            e["annotated"] = bool(e["spans"])

    all_records = questions + [e for d in daily for e in d["entries"]]
    payload = {
        "questions": questions,
        "daily": daily,
        "stats": {
            "questions": len(questions),
            "days": len(daily),
            "notes": sum(len(d["entries"]) for d in daily),
            "marks": sum(len(r["spans"]) for r in all_records),
            "annotated": sum(1 for r in all_records if r["annotated"]),
            "total": len(all_records),
        },
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("/*__DATA__*/", data_json)
    OUT.write_text(html, encoding="utf-8")

    for w in warn:
        print(w, file=sys.stderr)
    print(f"OK -> {OUT}")
    print(f"questions={payload['stats']['questions']} days={payload['stats']['days']} "
          f"notes={payload['stats']['notes']} marks={payload['stats']['marks']} "
          f"annotated={payload['stats']['annotated']}/{payload['stats']['total']}")

    if "--strict" in sys.argv:
        pending = [q["id"] for q in questions if not q["annotated"]]
        pending += [daily_key(d["date"], e["time"])
                    for d in daily for e in d["entries"] if not e["annotated"]]
        if pending:
            print("", file=sys.stderr)
            print("[待标注] 以下记录尚未由专家标注，请立即补标注：", file=sys.stderr)
            for p in pending:
                print("  - " + p, file=sys.stderr)
            sys.exit(1)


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
  .stars{font-size:13px;letter-spacing:2px;line-height:1}
  .stars .on{color:#ffb52e}
  .stars .off{color:rgba(255,255,255,.16)}
  .filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0 0 18px}
  .chip{
    appearance:none;font:inherit;font-size:12px;color:var(--sub);cursor:pointer;
    background:var(--panel);border:1px solid var(--line);border-radius:20px;
    padding:6px 12px;display:flex;align-items:center;gap:6px;transition:.15s;
  }
  .chip:hover{color:var(--txt);border-color:rgba(255,255,255,.2)}
  .chip.active{background:rgba(255,181,46,.14);border-color:rgba(255,181,46,.5);color:#ffd68a}
  .chip .on{color:#ffb52e;letter-spacing:1px}
  .chip .off{color:rgba(255,255,255,.18);letter-spacing:1px}
  .chip-n{font-size:11px;opacity:.8}
  .text{white-space:pre-wrap;word-break:break-word;font-size:15px;line-height:1.9}
  .kw{padding:1px 5px;border-radius:6px;font-weight:750;margin:0 1px}
  .mk-core{
    color:#ff6b86;font-weight:800;padding:1px 3px;border-radius:5px;
    background:linear-gradient(transparent 58%,rgba(255,92,122,.22) 58%);
  }
  .mk-key{color:#ffc861;font-weight:750;box-shadow:inset 0 -1px 0 rgba(255,200,97,.55)}
  .tag-na{
    font-size:11px;color:var(--sub);border:1px dashed var(--line);
    border-radius:20px;padding:1px 8px;opacity:.75;
  }
  .legend{display:flex;gap:14px;flex-wrap:wrap;margin-top:16px;font-size:12px;color:var(--sub)}
  .legend .kw{font-size:11px;font-weight:700}
  .daygroup{margin-bottom:30px}
  .daytitle{
    display:flex;align-items:center;gap:12px;font-size:17px;font-weight:600;
    margin:0 0 14px;color:var(--d);
  }
  .daytitle::after{content:"";flex:1;height:1px;background:var(--line)}
  .entry{border-left:2px solid rgba(77,212,172,.45);padding-left:16px;margin:0 0 16px 4px}
  .etime{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--sub);font-family:ui-monospace,Consolas,monospace;margin-bottom:4px}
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
    <div class="sub">问题与每日陈述，一处浏览 · 数据来自本地记录文件 · 问题星级为重要度（默认 3 星）</div>
    <div class="stats" id="stats"></div>
    <div class="legend" id="legend">
      <span>专家标注：</span>
      <span><span class="mk-core">核心重点</span> 关键判断 / 结论</span>
      <span><span class="mk-key">关键细节</span> 支撑性事实 / 标的 / 数值</span>
    </div>
  </header>

  <div class="tabs" role="tablist">
    <button class="tab active" data-t="q" role="tab">问题清单 <span class="badge" id="bq">0</span></button>
    <button class="tab" data-t="d" role="tab">每日陈述 <span class="badge" id="bd">0</span></button>
  </div>

  <section class="panel active" id="p-q" role="tabpanel"></section>
  <section class="panel" id="p-d" role="tabpanel"></section>

  <footer>由 scripts/build_gallery.py 生成 · 重点由专家逐条挑选，存于 标注/问题标注.json 与 标注/每日标注.json · 脚本只做渲染</footer>
</div>

<script>
const DATA = /*__DATA__*/;

function el(tag, cls, text){
  const n = document.createElement(tag);
  if(cls) n.className = cls;
  if(text !== undefined) n.textContent = text;
  return n;
}

// 问题星级：1–5，5 最重要；未标注按默认 3 星
function starsEl(n){
  const s = el('span','stars');
  s.appendChild(el('span','on','★'.repeat(n)));
  s.appendChild(el('span','off','☆'.repeat(5 - n)));
  s.title = '重要度 ' + n + ' / 5';
  return s;
}

function renderStats(){
  const box = document.getElementById('stats');
  const s = DATA.stats;
  [['问题', s.questions], ['记录天数', s.days], ['陈述条数', s.notes], ['重点标记', s.marks]].forEach(([label, val])=>{
    const c = el('div','stat');
    c.appendChild(el('b','',String(val)));
    c.appendChild(el('span','',label));
    box.appendChild(c);
  });
  document.getElementById('bq').textContent = s.questions;
  document.getElementById('bd').textContent = s.notes;
}

// 渲染专家标注：spans 只含原文片段，用 DOM 节点拼接，绝不拼 innerHTML（防注入）
function renderRich(text, spans){
  const box = el('div','text');
  if(!spans || !spans.length){ box.textContent = text; return box; }
  const hits = [];
  spans.forEach(s=>{
    if(!s || !s.t) return;
    let from = 0, idx;
    while((idx = text.indexOf(s.t, from)) !== -1){
      hits.push({start:idx, end:idx + s.t.length, level:(s.level === 'key' ? 'key' : 'core')});
      from = idx + s.t.length;
    }
  });
  // 按位置排序；同一位置保留更长的片段；重叠片段只保留靠前的
  hits.sort((a,b)=> a.start - b.start || (b.end - b.start) - (a.end - a.start));
  const kept = []; let lastEnd = -1;
  hits.forEach(h=>{ if(h.start >= lastEnd){ kept.push(h); lastEnd = h.end; } });
  let pos = 0;
  kept.forEach(h=>{
    if(h.start > pos) box.appendChild(document.createTextNode(text.slice(pos, h.start)));
    box.appendChild(el('span','mk-' + h.level, text.slice(h.start, h.end)));
    pos = h.end;
  });
  if(pos < text.length) box.appendChild(document.createTextNode(text.slice(pos)));
  return box;
}

// 星级筛选：多选任意 1–5 星组合，空集合 = 全部
const starFilter = new Set();

function renderQuestionFilters(){
  const bar = el('div','filters');
  const all = el('button','chip' + (starFilter.size ? '' : ' active'), '全部');
  all.addEventListener('click', ()=>{ starFilter.clear(); refreshQuestions(); });
  bar.appendChild(all);
  for(let i = 1; i <= 5; i++){
    const n = DATA.questions.filter(q=>q.stars === i).length;
    const chip = el('button','chip' + (starFilter.has(i) ? ' active' : ''));
    chip.appendChild(el('span','on','★'.repeat(i)));
    chip.appendChild(el('span','off','☆'.repeat(5 - i)));
    chip.appendChild(el('span','chip-n',String(n)));
    chip.title = i + ' 星问题（' + n + ' 条）';
    chip.addEventListener('click', ()=>{
      if(starFilter.has(i)) starFilter.delete(i); else starFilter.add(i);
      refreshQuestions();
    });
    bar.appendChild(chip);
  }
  return bar;
}

function questionCard(q){
  const c = el('article','card');
  const h = el('div','q-head');
  h.appendChild(el('span','qid',q.id));
  h.appendChild(el('span','date',q.date));
  h.appendChild(starsEl(q.stars));
  if(!q.annotated) h.appendChild(el('span','tag-na','待标注'));
  c.appendChild(h);
  c.appendChild(renderRich(q.text, q.spans));
  return c;
}

function refreshQuestions(){
  const box = document.getElementById('p-q');
  box.textContent = '';
  box.appendChild(renderQuestionFilters());
  const list = starFilter.size
    ? DATA.questions.filter(q=>starFilter.has(q.stars))
    : DATA.questions;
  if(!list.length){
    const e = el('div','empty');
    e.appendChild(el('div','big','◌'));
    e.appendChild(el('p','','没有符合筛选的问题'));
    e.appendChild(el('div','hint','点「全部」或放开筛选条件'));
    box.appendChild(e);
    return;
  }
  list.forEach(q=> box.appendChild(questionCard(q)));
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
  refreshQuestions();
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
      const eh = el('div','etime');
      eh.appendChild(document.createTextNode(en.time));
      if(!en.annotated) eh.appendChild(el('span','tag-na','待标注'));
      item.appendChild(eh);
      item.appendChild(renderRich(en.text, en.spans));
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
