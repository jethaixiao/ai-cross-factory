"""Offline course builder. External media programs run without shell expansion."""
import argparse
import csv
from html import escape as e
import json
import math
from pathlib import Path
import subprocess as sp
import tempfile

STYLE = """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;font:clamp(18px,2vw,46px)/1.6 system-ui;color:#132440}
section{padding:7vh 7vw;min-height:100vh;background:radial-gradient(#dce2eb 1px,transparent 1px) 0 0/24px 24px,#faf8ef}
h1{color:#0345bd;font-size:2.2em;line-height:1.25;border-bottom:3px solid;padding-bottom:.4em}
p,aside{white-space:pre-wrap;overflow-wrap:anywhere}p{background:white;border:2px solid;padding:1em;box-shadow:6px 6px #cedbf5}
small,button{background:#ffdd58;color:#14233b;padding:.35em .8em;font-weight:bold}
aside{font-size:.8em;border-left:5px solid orange;padding-left:1em}
.dark,.dark p{background:#10131b;color:white}.dark h1{color:#ffdd58}button{font:inherit;cursor:pointer}
@page{size:16in 9in;margin:0}@media print{section{break-after:page;min-height:99vh}*{print-color-adjust:exact}}
</style><body>"""
NAV = """<script>
let pages=[...document.querySelectorAll('section')],i=0;
function show(j){i=Math.min(pages.length-1,Math.max(j,0));pages.forEach((x,k)=>x.hidden=k!==i);scrollTo(0,0)}
onkeydown=ev=>{if(ev.key==='ArrowRight')show(i+1);if(ev.key==='ArrowLeft')show(i-1)};
for(let b of document.querySelectorAll('button'))b.onclick=async()=>{
let p=b.previousElementSibling;try{await navigator.clipboard.writeText(p.textContent);b.textContent='已复制'}
catch{getSelection().selectAllChildren(p);b.textContent='已选中，请手动复制'}};
onbeforeprint=()=>pages.forEach(x=>x.hidden=false);onafterprint=()=>show(i);show(0)
</script></body></html>"""


def card(label, title, body, note='', dark=False, copy=False):
    return (f'<section class="{"dark" if dark else "light"}"><small>{e(label)}</small>'
            f'<h1>{e(title)}</h1><p>{e(body)}</p>'
            + ('<button>复制提示词</button>' if copy else '')
            + (f'<aside>{e(note)}</aside>' if note else '') + '</section>')


def build(data, out):
    student, coach, quiz, key, voice = [], [], [], [], []
    assert data['scenes'], 'Empty course'
    for i, scene in enumerate(data['scenes'], 1):
        slide = card(data['title'], scene['title'], scene['body'], scene.get('reading'))
        student.append(slide)
        coach.append(slide)
        for field, label in [('action', '录屏操作'), ('prompt', '粘贴下面的提示词')]:
            if scene.get(field):
                coach.append(card(scene['title'], label, scene[field], dark=True, copy=field=='prompt'))
        voice.append(f"{i:03}  {scene.get('voice', scene['body'])}")
    for q in data.get('quiz', []):
        opts, a = q['options'], q['answer']
        if not 0 <= a < len(opts) or len(set(opts)) < 2:
            raise ValueError(q['question'])
        quiz.append(card('单选练习', q['question'], '\n'.join(
            f'{j+1}. {o}' for j, o in enumerate(opts))))
        key.append(f"{q['question']}\n{a+1}. {opts[a]}　{q['why']}")
    for name, pages in [('student', student), ('coach', coach), ('quiz', quiz)]:
        if pages:
            (out / (name+'.html')).write_text(STYLE+''.join(pages)+NAV, encoding='utf8')
    for name, rows in [('voice', voice), ('answers', key)]:
        (out / (name+'.txt')).write_text('\n\n'.join(rows), encoding='utf8')


def run(*args):
    sp.run(['ffmpeg', '-nostdin', '-v', 'error', *args], check=True)


def render(data, root, out, chrome):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=chrome)
        page = browser.new_page(viewport=dict(width=1920, height=1080))
        page.goto((out/'student.html').as_uri())
        page.evaluate('document.fonts.ready')
        for i in range(len(data['scenes'])):
            page.evaluate('j=>show(j)', i)
            if page.evaluate('document.documentElement.scrollHeight>1080 || document.documentElement.scrollWidth>1920'):
                raise ValueError(f'Slide {i+1} overflows, split it')
            page.screenshot(path=str(out/f'{i:03}.png'))
        page.pdf(path=str(out/'handout.pdf'), print_background=True, prefer_css_page_size=True)
        browser.close()
    scenes = data['scenes']
    if not any(s.get('audio') for s in scenes):
        return
    fps, start = 30, 0
    with tempfile.TemporaryDirectory(dir=out) as tmp, (out/'timeline.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['scene','start_frame','stop_exclusive','speech_seconds'])
        parts = []
        for i, s in enumerate(scenes):
            audio = (root/s['audio']).resolve(strict=True)
            pcm = sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(audio),
                                   '-ar','24000','-ac','1','-f','s16le','-'])
            if not pcm:
                raise ValueError('Empty audio')
            n = math.ceil(len(pcm)/1600)+24
            writer.writerow([i+1,start,start+n,round(len(pcm)/48000,4)])
            start += n
            src = ['-loop','1','-framerate','30','-i',str(out/f'{i:03}.png')]
            if s.get('clip'):
                src = ['-i',str((root/s['clip']).resolve(strict=True))]
            target = Path(tmp)/f'{i}.mp4'
            run(*src,'-an','-vf','fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,'
                'pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop=-1',
                '-frames:v',str(n),'-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast',str(target))
            parts.append(f"file '{i}.mp4'")
            with (Path(tmp)/'audio.raw').open('ab') as track:
                track.write((bytes(14400)+pcm).ljust(n*1600,b'\0'))
        manifest = Path(tmp)/'list.txt'
        manifest.write_text('\n'.join(parts))
        run('-f','concat','-i',str(manifest),'-f','s16le','-ar','24000','-ac','1',
            '-i',str(Path(tmp)/'audio.raw'),'-c:v','copy','-c:a','aac','-movflags','+faststart',str(out/'lesson.mp4'))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['build','render','check'])
    p.add_argument('source', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--chrome', action='store_true')
    args = p.parse_args()
    src, out = args.source.resolve(strict=True), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.mode == 'check':
        with (out/'review.log').open('w') as log:
            sp.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-i',str(src),
                    '-map','0:v:0','-map','0:a:0?','-vf',
                    'scale=320:-2,scdet=threshold=6,freezedetect=n=-50dB:d=4',
                    '-af','silencedetect=n=-42dB:d=1.5,ebur128=peak=true:framelog=verbose',
                    '-f','null','-'], stderr=log, check=True)
        return
    data = json.loads(src.read_text(encoding='utf8'))
    build(data, out)
    if args.mode == 'render':
        render(data, src.parent, out, 'chrome' if args.chrome else None)


if __name__ == '__main__':
    main()
