# -*- coding: utf-8 -*-
"""把本目录的 HTML 源文件导出为 PDF（Chrome/Edge 无头渲染 + 页面尺寸校正）。

用法：
    python 导出PDF.py                 # 导出到上一级目录的默认文件名
    python 导出PDF.py 某路径/out.pdf   # 导出到指定路径

依赖：pip install pymupdf；本机需装有 Chrome 或 Edge。
"""
import os
import re
import sys
import subprocess
import tempfile
import time
import urllib.parse

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, 'IBCS_Standards_2.0_CN.html')
DEFAULT_OUT = os.path.join(os.path.dirname(HERE), 'IBCS_Standards_2.0_CN.pdf')

PAGE_W, PAGE_H = 595.32, 841.92          # 原版页面尺寸（pt）
TITLE = 'International Business Communication Standards (IBCS)'
AUTHOR = 'Rolf Hichert and Jürgen Faisst'


# -*- coding: utf-8 -*-
"""R50：按英文原版恢复 244 个脚注/交叉引用/外部链接（196 图目录链接已由 HTML 提供）。"""
ROOT = os.path.dirname(HERE)
EN_PATH = os.path.join(ROOT, 'IBCS_Standards_2.0.pdf')

# 外链 → 中文锚文本（按页码定位）
EXT_MAP = {
    (2, 'creativecommons.org'): ['知识共享署名-相同方式共享 4.0 国际许可协议'],
    (2, 'www.ibcs.com'): ['www.ibcs.com'],
    (4, 'creativecommons.org'): ['https://creativecommons.org/licenses/by-sa/4.0/legalcode'],
    (7, 'ibcs.com/resource'): ['https://www.ibcs.com/resource/summary-need-of-standards-report-notation-manual/'],
    (8, 'ibcs.com/standards'): ['www.ibcs.com/standards'],
    (27, 'International_System_of_Units'): ['国际单位制（SI）'],
    (27, 'Iso_date'): ['ISO 8601'],
    (136, 'wiki/Circle'): ['圆形图表'],
    (136, 'wiki/Chart'): ['堆积柱形图'],
    (136, 'Circular_sector'): ['扇区'],
    (167, 'ibcs-with-success-poster/'): ['获取海报纸质版（仅限欧洲）。'],
    (167, 'ibcs-with-success-pdf-of-poster/'): ['获取海报的 PDF 文件并自行打印。'],
    (167, 'notation-manual-template'): ['在 ibcs-shop.com 获取符号表示法手册模板。'],
    (168, 'geni.us'): ['在 Amazon 上获取本书。'],
    (168, 'teachable'): ['在 ibcs.teachable.com 报名。'],
    (168, 'ibcs.com/training'): ['在 ibcs.com/training 查看本课程及其他课程。'],
}

# 标题/章节类跨 rect 链接的中文锚文本
TITLE_MAP = {
    (31, '3.3.'): 'UN 3.3',
    (96, 'Add visuals'): 'CO 5“添加视觉元素”',
    (141, 'CONDENSE'): '“凝练——提高信息密度”',
    (52, 'EX 2.5'): 'EX 2.5“替换交通灯”',
    (105, 'EX 2.4'): 'EX 2.4“替换意大利面图”',
}

FN_PAGES = {4, 7, 8, 15, 16, 24, 105, 137}
CODE = re.compile(r'([A-Z]{2}\s*\d+(?:\.\d+)?(?:-\d+)?)')


def spans_of_page(page):
    return [sp for bl in page.get_text('dict')['blocks'] if bl['type'] == 0
            for ln in bl['lines'] for sp in ln['spans']]



def figure_directory_rows(page):
    """从同一条链接内读取图题和页码，兼容页码单独成列的版式。"""
    for link in page.get_links():
        label = ' '.join(page.get_textbox(link['from']).split())
        match = re.fullmatch(r'图\s+([A-Z]{2}\s+[\d.]+(?:-\d+)?)\s*[：:]\s*(.+?)\s*(\d{1,3})', label)
        if not match:
            raise ValueError(f'P{page.number + 1} 图目录条目无法识别：{label}')
        code, title, number = match.groups()
        target = int(number)
        if link.get('page') != target - 1:
            raise ValueError(f'P{page.number + 1} 图 {code} 的跳转与页码不符')
        yield code, title, target


def restore(doc, en_path=EN_PATH):
    en = pymupdf.open(en_path)
    assert len(en) == len(doc) == 169
    toc = {}
    for pn in range(157, 162):
        for code, _, target in figure_directory_rows(doc[pn - 1]):
            toc[code] = target
    assert len(toc) == 196

    added, seen = [], set()
    def add(pn, rect, target=None, uri=None, tag=''):
        if rect is None or rect.is_empty: return
        key = (pn, round(rect.x0, 1), round(rect.y0, 1), round(rect.x1, 1), target, uri)
        if key in seen: return
        seen.add(key)
        added.append((pn, rect, target, uri, tag))

    def search_phrase(pn, phrase):
        return doc[pn - 1].search_for(phrase)

    for pn in (38, 65):
        for rect in search_phrase(pn, 'SA 4.5“链接注释”'):
            add(pn, rect, target=84, tag='annotation')
    if {pn for pn, _, _, _, tag in added if tag == 'annotation'} != {38, 65}:
        raise ValueError('无法定位 SA 4.5 的两处注释引用')

    for pn, phrase, target in (
        (72, 'EX 2.1“替换饼图和环形图”', 136),
        (73, 'UN 5.2“统一刻度标记”', 66),
        (74, 'UN 5.3“统一离群值标记”', 67),
        (82, 'UN 2.1“统一关键信息”', 27),
        (83, 'UN 1.1“统一术语和缩写”', 25),
        (83, 'UN 1.2“统一数字、单位与日期”', 26),
        (84, 'UN 5.1“统一突出显示标记”', 61),
        (85, 'UN 2.4“统一注释”', 38),
        (85, 'UN 5.1“统一突出显示标记”', 61),
        (89, 'UN 3.4“统一结构维度，使用垂直坐标轴”', 48),
        (92, 'EX 1.1“使用恰当的图表类型”', 96),
        (92, 'EX 1.2“使用恰当的表格类型”', 115),
        (94, 'EX 1.2“使用恰当的表格类型”', 115),
        (95, 'UN 2.4“统一注释”', 38),
        (95, 'UN 5.1“统一突出显示标记”', 61),
        (96, 'CO 4“添加视觉组件”', 146),
        (99, 'UN 3.3“统一时间段，使用水平坐标轴”', 46),
        (99, '根据 UN 3.3', 46),
        (105, '“语义规则”', 24),
        (106, 'SI 5.3“避免不必要的标签”', 22),
        (107, 'UN 3.4“统一结构维度，使用垂直坐标轴”', 48),
        (116, 'UN 4.1“统一情景分析”', 49),
        (117, 'UN 3.3“统一时间段，使用水平坐标轴”', 46),
        (122, '“结构化——组织内容”', 87),
        (129, '“结构化——组织内容”', 87),
        (136, 'CH 3.3“避免在地图中使用误导性的着色区域”', 72),
        (141, 'CO 5.2“在一页上展示相关图表”', 155),
        (154, '“校验——确保视觉完整性”', 68),
        (156, 'UN 2.3“统一图例和标签的位置”', 33),
    ):
        rects = search_phrase(pn, phrase)
        if len(rects) != 1:
            raise ValueError(f'P{pn} 无法唯一定位交叉引用：{phrase}')
        add(pn, rects[0], target=target, tag='rule')

    for pn in range(1, 170):
        if 157 <= pn <= 161: continue
        ep = en[pn - 1]; zp = doc[pn - 1]
        links = [l for l in ep.get_links() if l['kind'] in (1, 2)]
        # 预拼跨 rect 的相邻链接（同一目标、同一行或紧邻下一行）
        groups = []
        for l in links:
            if l['kind'] != 1: continue
            r = l['from']; T = l['page'] + 1
            placed = False
            for g in groups:
                if g['T'] == T and abs(g['r'].y0 - r.y0) < 4 and (r.x0 - g['r'].x1) < 30:
                    g['txt'] += ' ' + ep.get_textbox(r).strip()
                    g['r'] = pymupdf.Rect(g['r'].x0, g['r'].y0, max(g['r'].x1, r.x1), max(g['r'].y1, r.y1))
                    placed = True; break
            if not placed:
                groups.append({'T': T, 'r': pymupdf.Rect(r), 'txt': ep.get_textbox(r).strip()})
        # 跨行 "Figure" / "UN 3.1-3" 合并
        merged = []
        for g in groups:
            placed = False
            for m in merged:
                if m['T'] == g['T'] and -2 <= (g['r'].y0 - m['r'].y1) < 6 and \
                   (g['r'].x0 < m['r'].x0 or g['r'].x0 - m['r'].x1 < 30):
                    m['txt'] += ' ' + g['txt']
                    m['r'] = pymupdf.Rect(min(m['r'].x0, g['r'].x0), min(m['r'].y0, g['r'].y0),
                                          max(m['r'].x1, g['r'].x1), max(m['r'].y1, g['r'].y1))
                    placed = True; break
            if not placed: merged.append(dict(g))

        for l in links:
            r = l['from']
            a = ep.get_textbox(r).strip().replace('\n', ' ')
            if l['kind'] == 2:
                uri = l.get('uri', '')
                # 资源图片与英文原版同位，保留图片与文字各自的链接范围。
                if pn in (167, 168) and not a:
                    add(pn, pymupdf.Rect(r), uri=uri, tag='ext_logo')
                    continue
                phrases = None
                for (kp, key), phs in EXT_MAP.items():
                    if kp == pn and key in uri: phrases = phs; break
                if phrases:
                    for ph in phrases:
                        for rect in search_phrase(pn, ph):
                            add(pn, rect, uri=uri, tag='ext')
                elif not a.strip():
                    add(pn, pymupdf.Rect(r), uri=uri, tag='ext_logo')
                continue
            T = l['page'] + 1
            if (pn, T) in {(72, 136), (92, 96), (92, 115), (94, 115), (99, 146), (105, 157), (107, 146), (122, 15), (129, 15), (141, 154)}:
                continue  # 中文条名已单独链接，避免重复或沿用错误跳转。
            # 脚注号
            mfn = re.search(r'(\d{1,2})[\.,;:)\]”]?$', a)
            if pn in FN_PAGES and mfn and int(mfn.group(1)) <= 16:
                num = mfn.group(1)
                for sp in spans_of_page(zp):
                    if sp['size'] < 9.0 and sp['text'].strip() == num:
                        add(pn, pymupdf.Rect(sp['bbox']), target=T, tag='fn')
                        break
                continue
            # 图号引用（本 rect 或合并后的组）
            candidates = [a]
            for g in merged:
                if g['r'].intersects(r) or abs(g['r'].x0 - r.x0) < 4 and abs(g['r'].y0 - r.y0) < 4:
                    candidates.append(g['txt'])
            got = False
            for cand in candidates:
                if 'Figure' not in cand: continue
                for c in CODE.findall(cand):
                    if c not in toc: continue
                    rects = search_phrase(pn, '图 ' + c) or search_phrase(pn, '图' + c)
                    if rects:
                        # 同页多次出现时按相对纵坐标就近匹配
                        rel = r.y0 / 841.92
                        best = min(rects, key=lambda q: abs(q.y0 / 841.92 - rel))
                        add(pn, best, target=toc[c], tag='fig'); got = True
                    if got: break
                if got: break
            if got: continue
            # 规则号（非 Figure 引用，目标页以英文版为准）
            codes = CODE.findall(a)
            if codes and 'Figure' not in a:
                for c in codes:
                    for rect in search_phrase(pn, c):
                        add(pn, rect, target=T, tag='rule'); got = True
                    if got: break
            if got: continue
            # 规则/章节标题文本
            for (kp, key), ph in TITLE_MAP.items():
                if kp == pn and key in a:
                    for rect in search_phrase(pn, ph):
                        add(pn, rect, target=T, tag='title')
                    break
    for pn, rect, target, uri, tag in added:
        if uri:
            doc[pn - 1].insert_link({'kind': pymupdf.LINK_URI, 'from': rect, 'uri': uri})
        else:
            doc[pn - 1].insert_link({'kind': pymupdf.LINK_GOTO, 'from': rect, 'page': target - 1,
                                     'to': pymupdf.Point(0, 520 if tag == 'annotation' else 0)})
    return added




def find_browser():
    cands = [
        os.environ.get('CHROME_PATH', ''),
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    ]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit('找不到 Chrome/Edge，请把浏览器路径写入环境变量 CHROME_PATH')


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    browser = find_browser()
    with tempfile.TemporaryDirectory(prefix='ibcs_sarasa_export_') as profile:
        tmp = os.path.join(profile, 'rendered.pdf')
        url = 'file:///' + urllib.parse.quote(HTML.replace('\\', '/')) + '?v=115'
        cmd = [
            browser,
            '--headless=new',
            '--disable-gpu',
            '--no-pdf-header-footer',
            '--allow-file-access-from-files',
            '--user-data-dir=' + os.path.join(profile, 'chrome-profile'),
            '--disk-cache-dir=' + os.path.join(profile, 'disk-cache'),
            '--virtual-time-budget=180000',
            '--print-to-pdf=' + tmp,
            url,
        ]
        print('渲染中（约 30~60 秒）...')
        subprocess.run(cmd, check=True)

        deadline = time.monotonic() + 240
        last_size = 0
        stable_checks = 0
        while time.monotonic() < deadline:
            if os.path.exists(tmp):
                size = os.path.getsize(tmp)
                stable_checks = stable_checks + 1 if size > 0 and size == last_size else 0
                if stable_checks >= 3:
                    break
                last_size = size
            time.sleep(1)
        else:
            raise TimeoutError('Edge 未在 240 秒内完成 PDF 渲染')

        doc = pymupdf.open(tmp)
        if len(doc) != 169:
            raise ValueError(f'导出 PDF 页数异常：{len(doc)}')
        for page in doc:
            page.set_mediabox(pymupdf.Rect(0, 0, PAGE_W, PAGE_H))
        doc.set_metadata({
            'title': TITLE,
            'author': AUTHOR,
            'producer': 'Chrome headless + PyMuPDF (Sarasa Gothic re-typeset)',
        })
        added = restore(doc)
        print('已恢复交叉引用/脚注/外部链接 %d 个（总计 %d）' %
              (len(added), sum(len(p.get_links()) for p in doc)))
        doc.set_toc([
            [1, 'IBCS 与 ISO 24896 简介', 3], [1, '定义', 5], [1, '致谢', 8],
            [1, '目录', 11], [1, '符号表示法', 15],
            [2, '简化——避免杂乱', 16], [2, '统一——应用语义化符号表示法', 24],
            [2, '校验——确保视觉完整性', 68], [1, '构图', 77],
            [2, '阐明——传达信息', 78], [2, '结构化——组织内容', 87],
            [2, '表达——选择恰当的视觉呈现', 96], [2, '凝练——提高信息密度', 143],
            [1, '图目录', 157], [1, '术语与参考文献', 163], [1, '更多资源', 167],
        ])
        doc.save(out, garbage=3, deflate=True)
        doc.close()

    print('已导出:', out, '(169 页)' if len(pymupdf.open(out)) == 169 else '')


if __name__ == '__main__':
    main()
