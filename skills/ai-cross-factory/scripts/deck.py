"""Offline HTML. Operator content never enters the student DOM."""

from html import escape as esc
from .project import speech

CSS = """*{box-sizing:border-box}body{margin:0;--ink:#142447;--accent:#063cbe;--bg:#faf8f1;--sheet:white;--chip:#ffdb53;font:clamp(18px,2vw,46px)/1.55 system-ui;color:var(--ink)}
.jade{--accent:#00655b;--bg:#ecf6ee;--chip:#ffbf83}
.night{--ink:#eff5ff;--accent:#8cbaff;--sheet:#172542;--bg:#0c1629;--chip:#b4ffcd}
section{padding:8vh 7vw;min-height:100vh;background:radial-gradient(#7393ac30 1px,transparent 1px) 0 0/24px 24px,var(--bg)}
header{color:var(--accent);font-size:.76em;font-weight:750;letter-spacing:.05em}
small,button{display:inline-block;background:var(--chip);padding:.22em .68em;border:2px solid #112344;border-radius:.3em;color:#112344;font-weight:750;margin-right:1em}
h1{font-size:2.05em;line-height:1.2;letter-spacing:-.035em;color:var(--accent);margin:.58em 0;padding-bottom:.34em;border-bottom:3px solid}
p,aside,h1{white-space:pre-wrap;overflow-wrap:anywhere}p{background:var(--sheet);padding:1em;border:2px solid;box-shadow:7px 7px #7893b455}
aside{border-left:6px solid #fa9424;padding-left:1em;font-size:.83em}
.dark{--ink:white;--sheet:#181818;--bg:#060606;--accent:#ffdb53;color:white}
button{cursor:pointer;font:inherit}nav{position:fixed;bottom:0;right:0;padding:10px;font-size:16px;background:#111;color:white}
nav button{margin:0 5px}nav:empty{display:none}a{color:inherit}
@page{size:16in 9in;margin:0}@media print{section{break-after:page;min-height:99vh}nav{display:none}*{print-color-adjust:exact}}
"""
JS = """const pages=Array.from(document.querySelectorAll('section')), nav=document.querySelector('nav');
let i=0,t=null,marks=[];
function show(n){i=Math.min(pages.length-1,Math.max(0,n));pages.forEach((p,k)=>p.hidden=i!==k);scrollTo(0,0)}
onkeydown=e=>{if(e.key==='ArrowRight')show(i+1);if(e.key==='ArrowLeft')show(i-1)};
for(const b of document.querySelectorAll('.copy'))b.onclick=async()=>{
const p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent);b.textContent='已复制'}
catch{getSelection().selectAllChildren(p);b.textContent='请手动复制'}};
if(nav){
 const label=nav.querySelector('span');
 function mark(type){if(t===null)t=performance.now();
 marks.push({seconds:+((performance.now()-t)/1000).toFixed(3),scene:pages[i].dataset.id,page:i+1,type});
 label.textContent=marks.length+' 个标记 · '+type}
 nav.querySelector('#mark').onclick=()=>mark(t===null?'开始':'动作');
 nav.querySelector('#retry').onclick=()=>mark('重录');
 nav.querySelector('#save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(marks,null,2)]));a.download='marks.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
}
onbeforeprint=()=>pages.forEach(p=>p.hidden=false);onafterprint=()=>show(i);show(0)
"""


def card(key, label, title, body, note="", kind="学生课件", copy=False):
    dark = kind in ["讲师操作", "讲师提示词"]
    return (
        f'<section class="{"dark" if dark else "slide"}" data-id="{key}">'
        f"<header><small>{kind}</small>{esc(label)}</header>"
        f"<h1>{esc(title)}</h1><p>{esc(body)}</p>"
        + ('<button class="copy">一键复制</button>' if copy else "")
        + (f"<aside>{esc(note)}</aside>" if note else "")
        + "</section>"
    )


def build(d, out):
    student, coach, quiz, key, voice = [], [], [], [], []
    for s in d["scenes"]:
        k = s["id"]
        page = card(k, d["title"], s["title"], s["body"], s.get("reading"))
        student.append(page)
        coach.append(page)
        note = "\n".join(
            label + s[name]
            for name, label in [("material", "素材 · "), ("expect", "验收 · ")]
            if s.get(name)
        )
        if s.get("action") or note:
            coach.append(
                card(
                    k,
                    s["title"],
                    "录屏操作",
                    s.get("action", "检查结果"),
                    note,
                    "讲师操作",
                )
            )
        if s.get("prompt"):
            coach.append(
                card(
                    k,
                    s["title"],
                    "粘贴下面的提示词",
                    s["prompt"],
                    note,
                    "讲师提示词",
                    True,
                )
            )
        voice.append(f"{k}  {s.get('role', '讲师')}  {speech(d, s)}")
    for i, q in enumerate(d.get("quiz", [])):
        quiz.append(
            card(
                str(i),
                d["title"],
                q["question"],
                "\n".join(f"{j + 1}. {o}" for j, o in enumerate(q["options"])),
                kind="单选练习",
            )
        )
        key.append(
            f"{q['question']}\n{q['answer'] + 1}. {q['options'][q['answer']]}　{q['why']}"
        )
    nav = "<nav><span>录制计时</span><button id=mark>开始 / 标记</button><button id=retry>重录</button><button id=save>导出</button></nav>"
    for name, pages in [("student", student), ("coach", coach), ("quiz", quiz)]:
        if pages:
            html = f'<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(d["title"])}</title><style>{CSS}</style><body class="{d.get("theme", "paper")}">'
            html += (
                "".join(pages)
                + (nav if name == "coach" else "")
                + f"<script>{JS}</script></body></html>"
            )
            (out / (name + ".html")).write_text(html, encoding="utf8")
    for name, rows in [("voice", voice), ("answers", key)]:
        (out / (name + ".txt")).write_text("\n\n".join(rows), encoding="utf8")
