"""지식 베이스 md → 책처럼 짠 PDF (A4, Chromium 인쇄: 노드 playwright 사용).

실행: python3 kb_pdf.py docs/expert/kb_part1_aging_muscle.md
출력: output/expert/<같은 이름>.pdf

쪽 짜기 규칙 (출판 검수 기준, 2026-12-10):
- 장(## 제목)은 늘 새 쪽에서 시작한다. 첫 쪽(제목·읽는 법) 다음 쪽은 차례
- 제목과 장 첫 줄은 다음 내용과 같은 쪽에 둔다 (제목만 쪽 끝에 홀로 남지 않게)
- 그림은 쪽을 넘겨 자르지 않는다. 남은 자리에 안 들어가면 같은 절의 본문을 먼저 채우고
  그림은 다음 쪽 맨 위로 보낸다 (출판 관행). 다음 제목이 오기 전에 반드시 내려놓는다
- 목록은 항목 단위로, 표는 줄 단위로 나누고 이어지는 쪽에 표 머리줄을 다시 단다
- 쪽 아래 빈 자리가 크면(40mm 이상) '쉬어 가는 글' 상자(속담·격언·짧은 참고 글)로 채운다
- 쪽 위에 장 이름(머리글), 아래에 쪽 번호
"""
import json
import os
import re
import subprocess
import sys

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "fonts"))
RUNNING = "건강을 읽는 시간 · 노인운동 지식 베이스 1부"

# 쉬어 가는 글: 속담·격언(뜻풀이는 지식 베이스 안 내용과 맞춤). 출처가 불분명한 '누가 한 말'은 넣지 않는다
FILLERS = [
    ("천 리 길도 한 걸음부터", "운동도 오늘 의자에서 한 번 일어나는 데서 시작합니다."),
    ("티끌 모아 태산", "하루 몇 분씩 쌓은 움직임이 근육과 뼈를 지킵니다."),
    ("구르는 돌에는 이끼가 끼지 않는다", "자주 움직이는 몸은 쉽게 굳지 않습니다."),
    ("급할수록 돌아가라", "준비운동과 정리운동을 건너뛰지 않는 것이 가장 빠른 길입니다."),
    ("늦었다고 생각할 때가 가장 빠를 때다", "90세 안팎 어르신도 근력 운동으로 다리 힘이 늘었다는 연구가 있습니다(Fiatarone, 1990)."),
    ("돌다리도 두들겨 보고 건너라", "새 운동을 시작하기 전 몸 상태를 살피고, 지병이 있으면 의사와 먼저 상의합니다."),
    ("낙숫물이 댓돌을 뚫는다", "작은 반복이 쌓이면 큰 변화가 됩니다."),
    ("시작이 반이다", "운동화를 신고 문을 나서는 순간, 절반은 한 셈입니다."),
    ("소 잃고 외양간 고친다", "넘어진 뒤가 아니라 넘어지기 전에 다리 힘과 균형을 챙깁니다."),
    ("백지장도 맞들면 낫다", "함께 걷는 짝이 있으면 운동이 오래 갑니다."),
    ("일소일소 일노일로 (一笑一少 一怒一老)", "한 번 웃으면 한 번 젊어지고, 한 번 성내면 한 번 늙는다는 옛말입니다."),
    ("무쇠도 갈면 바늘 된다", "꾸준함을 이기는 운동은 없습니다."),
    ("모든 움직임이 건강에 보탬이 됩니다", "세계보건기구(WHO) 신체활동 지침(2020)의 핵심 메시지 'Every move counts'."),
    ("나이보다 습관, 지금부터도 늦지 않다", "이 채널이 어르신 몸을 바라보는 기본 시각입니다."),
    ("몸이 천 냥이면 눈이 구백 냥", "눈은 귀 속 평형 기관, 발바닥 감각과 함께 균형을 잡는 세 센서 가운데 하나입니다."),
    ("호미로 막을 것을 가래로 막는다", "밤에 켜 두는 작은 불 하나가 큰 사고를 막습니다."),
    ("첫술에 배부르랴", "운동 효과는 몇 주를 꾸준히 해야 몸으로 느껴집니다."),
    ("공든 탑이 무너지랴", "꾸준히 쌓은 다리 힘이 혼자 서고 걷는 하루를 지켜 줍니다."),
    ("열 번 찍어 안 넘어가는 나무 없다", "한 번에 많이보다 여러 번 나눠서, 자주 하는 것이 좋습니다."),
    ("아는 길도 물어 가라", "익숙한 동작일수록 바른 자세를 한 번 더 확인합니다."),
    ("가랑비에 옷 젖는 줄 모른다", "오래 앉아 있는 시간이 하루하루 쌓이면 몸이 먼저 압니다."),
    ("세 살 버릇 여든까지 간다", "몸에 밴 습관은 오래 갑니다. 오늘 들인 좋은 습관도 그만큼 오래 갑니다."),
    ("쇠뿔도 단김에 빼라", "마음먹은 오늘, 의자에서 일어나기 다섯 번부터 해 봅니다."),
    ("우물을 파도 한 우물을 파라", "동작 여러 개보다 한 가지를 꾸준히 하는 편이 낫습니다."),
    ("등잔 밑이 어둡다", "넘어짐은 익숙한 집 안에서도 일어납니다. 문턱과 발밑을 먼저 살핍니다."),
    ("뿌린 대로 거둔다", "오늘 움직인 만큼 내일의 몸이 답합니다."),
]

CSS = f"""
@font-face {{ font-family: P; font-weight: 400; src: url('file://{FONTS}/Pretendard-SemiBold.ttf'); }}
@font-face {{ font-family: P; font-weight: 700; src: url('file://{FONTS}/Pretendard-ExtraBold.ttf'); }}
@page {{ size: A4; margin: 0; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: P, sans-serif; font-size: 10.5pt; line-height: 1.6; color: #222; }}
#src {{ position: absolute; left: -10000px; top: 0; width: 178mm; }}
.page {{ width: 210mm; height: 297mm; position: relative; box-sizing: border-box; padding: 20mm 16mm 0 16mm;
  overflow: hidden; break-after: page; page-break-after: always; }}
.page:last-child {{ break-after: auto; page-break-after: auto; }}
.content {{ height: 254mm; overflow: hidden; }}
.content > :first-child {{ margin-top: 0 !important; }}
.rh {{ position: absolute; top: 9mm; left: 16mm; right: 16mm; display: flex; justify-content: space-between;
  font-size: 7.5pt; color: #888; border-bottom: 0.5px solid #ccc; padding-bottom: 1.5mm; }}
.pf {{ position: absolute; bottom: 9mm; left: 0; right: 0; text-align: center; font-size: 8pt; color: #888; }}
h1 {{ color: #1F6B4F; font-size: 22pt; line-height: 1.3; border-bottom: 4px solid #FFD400; padding-bottom: 8px; margin: 0 0 14px; }}
h2 {{ color: #fff; background: #1F6B4F; padding: 7px 12px; border-radius: 6px; font-size: 15pt; margin: 22px 0 12px; }}
h2.chapter {{ font-size: 18pt; padding: 12px 14px; margin-top: 0; }}
h3 {{ color: #1F6B4F; font-size: 12.5pt; border-left: 6px solid #FFD400; padding-left: 8px; margin: 18px 0 8px; }}
p {{ margin: 6px 0; }}
ul, ol {{ margin: 6px 0; padding-left: 20px; }}
li {{ margin: 2px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 8px 0; }}
th {{ background: #1F6B4F; color: #fff; padding: 4px 6px; text-align: left; }}
td {{ border: 1px solid #ccc; padding: 4px 6px; vertical-align: top; }}
tr:nth-child(even) td {{ background: #FFF8E7; }}
blockquote {{ background: #FFF8E7; border-left: 5px solid #1F6B4F; margin: 8px 0; padding: 6px 12px; }}
hr {{ display: none; }}
code {{ font-size: 9pt; background: #f2f2f2; padding: 0 3px; }}
figure {{ margin: 8px 0 12px; text-align: center; }}
figure img {{ display: block; margin: 0 auto; max-width: 100%; max-height: 200mm; width: auto; height: auto;
  border: 1px solid #ddd; border-radius: 6px; }}
figcaption {{ font-size: 8.5pt; color: #666; margin-top: 3px; }}
.fill {{ display: flex; flex-direction: column; justify-content: center; gap: 8mm; }}
.rest {{ background: #FFF8E7; border-left: 6px solid #FFD400; border-radius: 6px; padding: 6mm 8mm; }}
.rest .tag {{ font-size: 8pt; color: #1F6B4F; letter-spacing: 1px; }}
.rest .big {{ font-size: 16pt; font-weight: 700; color: #1F6B4F; margin: 1mm 0; line-height: 1.35; }}
.rest .sub {{ font-size: 10pt; color: #444; }}
.toc h2 {{ margin-top: 0; }}
.toc .row {{ display: flex; align-items: baseline; font-size: 11.5pt; margin: 3.2mm 0; }}
.toc .row .t {{ white-space: nowrap; }}
.toc .row .dots {{ flex: 1; border-bottom: 1.5px dotted #aaa; margin: 0 2mm; transform: translateY(-1mm); }}
.toc .row.ch .t {{ font-weight: 700; color: #1F6B4F; }}
"""

JS = r"""
async (cfg) => {
  await document.fonts.ready;
  const MM = (() => { const d = document.createElement('div'); d.style.height = '100mm'; document.body.appendChild(d);
                      const v = d.offsetHeight / 100; d.remove(); return v; })();
  const src = document.getElementById('src'), out = document.getElementById('out');
  const pages = []; let content = null, chapter = '', sticky = [], deferred = [], tocPage = null;

  function newPage(kind) {
    const pg = document.createElement('div'); pg.className = 'page';
    pg.innerHTML = '<div class="rh"><span></span><span></span></div><div class="content"></div><div class="pf"></div>';
    pg.dataset.chapter = chapter; pg.dataset.kind = kind || '';
    out.appendChild(pg); pages.push(pg); content = pg.querySelector('.content');
  }
  const over = () => content.scrollHeight > content.clientHeight + 1;
  const isEmpty = () => content.children.length === 0;
  function breakPage(carry) {
    const c = carry ? sticky.slice() : [];
    c.forEach(e => e.remove());
    newPage();
    const d = deferred; deferred = [];
    d.forEach(f => { content.appendChild(f); if (over() && content.children.length > 1) { f.remove(); newPage(); content.appendChild(f); } });
    c.forEach(e => content.appendChild(e));
  }
  function flushDeferred() { if (deferred.length) breakPage(false); }

  function splitInto(el) {             // 목록은 항목, 표는 줄 단위로 나눔. 남은 부분을 돌려줌
    const isTable = el.tagName === 'TABLE';
    const holder = isTable ? el.tBodies[0] : el;
    const items = [...holder.children];
    const part = el.cloneNode(false);
    let box = part;
    if (isTable) { if (el.tHead) part.appendChild(el.tHead.cloneNode(true)); box = document.createElement('tbody'); part.appendChild(box); }
    content.appendChild(part);
    let n = 0;
    for (const it of items) { box.appendChild(it); if (over()) { it.remove(); break; } n++; }
    if (n < 1) { part.remove(); items.forEach(it => holder.appendChild(it)); return 'none'; }
    if (n === items.length) return null;
    const rest = el.cloneNode(false);
    let rbox = rest;
    if (isTable) { if (el.tHead) rest.appendChild(el.tHead.cloneNode(true)); rbox = document.createElement('tbody'); rest.appendChild(rbox); }
    items.slice(n).forEach(it => rbox.appendChild(it));
    if (el.tagName === 'OL') rest.start = (el.start || 1) + n;
    return rest;
  }

  function place(el, prevTag) {
    const tag = el.tagName;
    if (tag === 'HR') return;
    if (tag === 'H1') { newPage('title'); content.appendChild(el); return; }
    if (tag === 'H2') {
      flushDeferred();
      const front = el.textContent.trim() === '읽는 법';
      if (!front) {
        if (!tocPage) { newPage('toc'); tocPage = pages[pages.length - 1]; }
        chapter = el.textContent.trim();
        if (/^\d+장/.test(chapter)) el.classList.add('chapter');
        newPage('chapter');
      }
      content.appendChild(el); sticky = [el]; return;
    }
    if (tag === 'H3') {
      flushDeferred();
      content.appendChild(el);
      if (over()) { el.remove(); breakPage(true); content.appendChild(el); }
      sticky.push(el); return;
    }
    content.appendChild(el);
    if (!over()) { if (prevTag === 'H2' && tag === 'P') sticky.push(el); else sticky = []; return; }
    el.remove();
    const onlySticky = content.children.length === sticky.length;
    if (tag === 'FIGURE') {
      if (isEmpty()) { content.appendChild(el); return; }
      if (sticky.length) { breakPage(true); content.appendChild(el); if (over() && content.children.length > 1) { el.remove(); newPage(); content.appendChild(el); } sticky = []; return; }  // 제목 바로 아래 그림은 제목과 함께 넘김
      if (deferred.length) { flushDeferred(); return place(el, tag); }
      deferred.push(el); return;          // 그림은 다음 쪽 맨 위로, 본문은 먼저 채움
    }
    if ((tag === 'UL' || tag === 'OL' || tag === 'TABLE') && !onlySticky) {
      const r = splitInto(el);
      if (r === 'none') { breakPage(true); return place(el, tag); }
      sticky = [];
      if (r) { breakPage(false); return place(r, tag); }
      return;
    }
    if (tag === 'UL' || tag === 'OL' || tag === 'TABLE') {   // 제목만 있는 쪽: 제목 아래부터 나눠 채움
      const r = splitInto(el);
      if (r === 'none') { breakPage(true); content.appendChild(el); sticky = []; return; }
      sticky = [];
      if (r) { breakPage(false); return place(r, tag); }
      return;
    }
    if (isEmpty()) { content.appendChild(el); return; }
    breakPage(true); content.appendChild(el); sticky = [];
  }

  let prev = '';
  for (const el of [...src.children]) { place(el, prev); prev = el.tagName; }
  flushDeferred();

  // 차례
  if (tocPage) {
    let html = '<div class="toc"><h2>차례</h2>';
    pages.forEach((pg, i) => {
      const h = pg.querySelector('.content > h2');
      if (pg.dataset.kind === 'chapter' && h) {
        const ch = /^\d+장/.test(h.textContent) ? ' ch' : '';
        html += `<div class="row${ch}"><span class="t">${h.textContent}</span><span class="dots"></span><span>${i + 1}</span></div>`;
      }
    });
    tocPage.querySelector('.content').innerHTML = html + '</div>';
  }

  // 빈 자리 채우기
  let fi = 0; const MIN = 36 * MM;
  for (const pg of pages) {
    if (pg.dataset.kind === 'title' || pg.dataset.kind === 'toc') continue;
    const c = pg.querySelector('.content');
    c.style.height = 'auto'; const used = c.offsetHeight; c.style.height = '';
    const free = c.clientHeight - used;
    if (free < MIN) continue;
    const wrap = document.createElement('div'); wrap.className = 'fill';
    wrap.style.height = (free - 2 * MM) + 'px';
    c.appendChild(wrap);
    let left = free - 4 * MM, count = 0;
    const maxBox = free > 110 * MM ? 2 : 1;           // 한 쪽에 상자 1개(아주 빈 쪽만 2개), 같은 글은 다시 쓰지 않음
    while (count < maxBox && fi < cfg.fillers.length) {
      const [big, sub] = cfg.fillers[fi];
      const b = document.createElement('div'); b.className = 'rest';
      b.innerHTML = `<div class="tag">쉬어 가는 글</div><div class="big">${big}</div><div class="sub">${sub}</div>`;
      wrap.appendChild(b);
      const h = b.offsetHeight + 6 * MM;
      if (h > left) { b.remove(); break; }
      left -= h; fi++; count++;
    }
    if (!count) wrap.remove();
  }

  // 머리글·쪽 번호
  pages.forEach((pg, i) => {
    const sp = pg.querySelectorAll('.rh span');
    if (pg.dataset.kind === 'title') pg.querySelector('.rh').remove();
    else { sp[0].textContent = cfg.running; sp[1].textContent = pg.dataset.chapter || '차례'; }
    pg.querySelector('.pf').textContent = `${i + 1} / ${pages.length}`;
  });
  // 검사: 넘친 쪽, 제목으로 끝나는 쪽, 쪽마다 남은 빈 자리(mm)
  const report = [];
  pages.forEach((pg, i) => {
    const c = pg.querySelector('.content');
    if (c.scrollHeight > c.clientHeight + 1) report.push(`넘침 ${i + 1}`);
    const last = [...c.children].filter(e => !e.classList.contains('fill')).pop();
    if (last && /^H[23]$/.test(last.tagName)) report.push(`제목 홀로 ${i + 1}`);
    c.style.height = 'auto'; const used = c.offsetHeight; c.style.height = '';
    report.push(`p${i + 1}:${Math.round((c.clientHeight - used) / MM)}`);
  });
  src.remove();
  return report;
}
"""


def figures(body):
    """그림만 든 문단을 그림마다 따로 떼어 figure(그림 + 출처 설명)로 바꾸고, 작업 메모(주석)는 뺀다."""
    def para(m):
        out = []
        for im in re.findall(r"<img [^>]*>", m.group(1)):
            alt = re.search(r'alt="([^"]*)"', im)
            cap = f"<figcaption>{alt.group(1)}</figcaption>" if alt else ""
            out.append(f"<figure>{im}{cap}</figure>")
        return "\n".join(out)
    body = re.sub(r"<p>((?:\s*<img [^>]*>\s*)+)</p>", para, body)
    return re.sub(r"<!--.*?-->", "", body, flags=re.S)


def build(md_path):
    md_path = os.path.abspath(md_path)
    text = open(md_path, encoding="utf-8").read()
    body = figures(markdown.markdown(text, extensions=["tables", "sane_lists"]))
    html = (f"<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body><div id='out'></div><div id='src'>{body}</div></body></html>")
    out_dir = os.path.join(HERE, "output", "expert")
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(md_path))[0]
    html_path = os.path.join(os.path.dirname(md_path), f".{name}.print.html")  # 그림 상대 경로 유지
    open(html_path, "w", encoding="utf-8").write(html)
    pdf_path = os.path.join(out_dir, name + ".pdf")
    m = re.search(r"^#\s*(노인운동 지식 베이스 \d부|헬스케어지도사 지식 베이스(?: \d부)?|운동처방전문가 지식 베이스 \d부)", text, flags=re.M)
    running = f"건강을 읽는 시간 · {m.group(1)}" if m else RUNNING
    cfg = {"fillers": FILLERS, "running": running}
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps('file://' + html_path)},{{waitUntil:'networkidle'}});"
          "await p.emulateMedia({media:'print'});"
          f"const r=await p.evaluate({JS},{json.dumps(cfg, ensure_ascii=False)});console.log(JSON.stringify(r));"
          f"await p.pdf({{path:{json.dumps(pdf_path)},format:'A4',printBackground:true,preferCSSPageSize:true,"
          "margin:{top:'0',bottom:'0',left:'0',right:'0'}});await b.close();})();")
    try:
        res = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
    finally:
        os.remove(html_path)
    print(res.stdout.strip())
    return pdf_path


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(build(a))
