"""지식 베이스 md → 그림이 들어간 PDF (A4, Chromium 인쇄: 노드 playwright 사용).

실행: python3 kb_pdf.py docs/expert/kb_part1_aging_muscle.md
출력: output/expert/<같은 이름>.pdf
"""
import os
import sys

import json
import subprocess

import re

import markdown


def figures(body):
    """그림만 든 문단을 그림마다 따로 떼어 figure로 바꾸고, 바로 앞 제목과 첫 그림을 한 덩어리로 묶는다.
    (한 문단에 그림 여러 장이 묶이면 한 쪽에 안 들어가 빈 쪽이 생기고 제목이 홀로 남는다)"""
    def para(m):
        imgs = re.findall(r"<img [^>]*>", m.group(1))
        out = []
        for im in imgs:
            alt = re.search(r'alt="([^"]*)"', im)
            cap = f"<figcaption>{alt.group(1)}</figcaption>" if alt else ""
            out.append(f"<figure>{im}{cap}</figure>")
        return "\n".join(out)
    body = re.sub(r"<p>((?:\s*<img [^>]*>\s*)+)</p>", para, body)
    body = re.sub(r"(<h[23][^>]*>.*?</h[23]>)\s*(<figure>.*?</figure>)", r"<div class='keep'>\1\2</div>", body, flags=re.S)
    return body

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "fonts"))

CSS = f"""
@font-face {{ font-family: P; font-weight: 400; src: url('file://{FONTS}/Pretendard-SemiBold.ttf'); }}
@font-face {{ font-family: P; font-weight: 700; src: url('file://{FONTS}/Pretendard-ExtraBold.ttf'); }}
@page {{ size: A4; margin: 16mm 14mm 16mm 14mm; }}
body {{ font-family: P, sans-serif; font-size: 10.5pt; line-height: 1.6; color: #222; }}
h1 {{ color: #1F6B4F; font-size: 21pt; border-bottom: 4px solid #FFD400; padding-bottom: 6px; }}
h2 {{ color: #fff; background: #1F6B4F; padding: 6px 12px; border-radius: 6px; font-size: 15pt; margin-top: 26px; break-after: avoid; }}
h3 {{ color: #1F6B4F; font-size: 12.5pt; border-left: 6px solid #FFD400; padding-left: 8px; break-after: avoid; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 8px 0; }}
th {{ background: #1F6B4F; color: #fff; padding: 4px 6px; text-align: left; }}
td {{ border: 1px solid #ccc; padding: 4px 6px; vertical-align: top; }}
tr:nth-child(even) td {{ background: #FFF8E7; }}
blockquote {{ background: #FFF8E7; border-left: 5px solid #1F6B4F; margin: 8px 0; padding: 6px 12px; }}
figure {{ margin: 8px 0 12px; text-align: center; break-inside: avoid; page-break-inside: avoid; }}
figure img {{ display: block; margin: 0 auto; max-width: 100%; max-height: 205mm; width: auto; height: auto;
  border: 1px solid #ddd; border-radius: 6px; }}
figcaption {{ font-size: 8.5pt; color: #666; margin-top: 3px; }}
.keep {{ break-inside: avoid; page-break-inside: avoid; }}
h2, h3 {{ page-break-after: avoid; }}
code {{ font-size: 9pt; background: #f2f2f2; padding: 0 3px; }}
"""


def build(md_path):
    md_path = os.path.abspath(md_path)
    text = open(md_path, encoding="utf-8").read()
    body = figures(markdown.markdown(text, extensions=["tables", "sane_lists"]))
    html = f"<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    out_dir = os.path.join(HERE, "output", "expert")
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(md_path))[0]
    html_path = os.path.join(os.path.dirname(md_path), f".{name}.print.html")  # 그림 상대 경로 유지
    open(html_path, "w", encoding="utf-8").write(html)
    pdf_path = os.path.join(out_dir, name + ".pdf")
    footer = ("<div style='font-size:8px;width:100%;text-align:center;color:#888'>"
              "건강을 읽는 시간 · 노인운동 지식 베이스 · <span class='pageNumber'></span>/<span class='totalPages'></span></div>")
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto({json.dumps('file://' + html_path)},{{waitUntil:'networkidle'}});"
          f"await p.pdf({{path:{json.dumps(pdf_path)},format:'A4',printBackground:true,displayHeaderFooter:true,"
          f"headerTemplate:'<span></span>',footerTemplate:{json.dumps(footer)},"
          "margin:{top:'16mm',bottom:'18mm',left:'14mm',right:'14mm'}});await b.close();})();")
    try:
        subprocess.run(["node", "-e", js], check=True)
    finally:
        os.remove(html_path)
    return pdf_path


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(build(a))
