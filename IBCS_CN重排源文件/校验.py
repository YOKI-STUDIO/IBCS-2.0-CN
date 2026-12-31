# -*- coding: utf-8 -*-
"""按《IBCS_中文版规范与修正记录.md》校验成品 PDF（页数/字体/链接/页脚）。

用法：
    python 校验.py                  # 校验上一级目录的默认成品
    python 校验.py 某路径.pdf       # 校验指定 PDF
退出码 0 = 全部通过，1 = 有失败。
"""
import os
import re
import sys

import re
import pymupdf
from 导出PDF import figure_directory_rows

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PDF = os.path.join(os.path.dirname(HERE), 'IBCS_Standards_2.0_CN.pdf')
PDF = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF

PAGE_W, PAGE_H = 595.32, 841.92
N_PAGES = 169
ITALIC_PAD = 0.0   # R51 下划线不改变字宽与 bbox，右缘容差归零
NO_FOOTER = {1, 76, 162}
ROMAN = {2: 'ii', 3: 'iii', 4: 'iv', 5: 'v', 6: 'vi', 7: 'vii',
         8: 'viii', 9: 'ix', 10: 'x', 11: 'xi', 12: 'xii', 13: 'xiii', 14: 'xiv'}
ROMAN_RIGHT_X = {3: 526.00, 5: 528.10, 7: 524.10, 9: 526.20, 11: 526.20, 13: 522.10}
ROMAN_RIGHT_COLOR = '4c4d4f'
BANNERS = {
    '符号表示法': 1,
    '符号表示法 > 简化——避免杂乱': 8,
    '符号表示法 > 统一——应用语义化符号表示法': 44,
    '符号表示法 > 校验——确保视觉完整性': 8,
    '构图': 1,
    '构图 > 凝练——提高信息密度': 14,
    '构图 > 表达——选择恰当的视觉呈现': 47,
    '构图 > 结构化——组织内容': 9,
    '构图 > 阐明——传达信息': 9,
    '图目录': 5,
    '术语与参考文献': 4,
    '更多资源': 3,
}
LINK_COUNTS = {157: 40, 158: 43, 159: 43, 160: 43, 161: 27}
BAD_WORDS = ('VERSION', '版本', '第 ', '2.0版', '版>', '–', '视觉元素', '可视化', '视觉化',
             '语意', '传递信息')
FONTS = {'Sarasa-Gothic-SC-Regular', 'Sarasa-Gothic-SC-Bold'}

passed = 0
failed = []


def check(cond, msg):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(msg)


def footer_spans(page):
    out = []
    for bl in page.get_text('dict')['blocks']:
        if bl['type'] != 0:
            continue
        for ln in bl['lines']:
            for sp in ln['spans']:
                if sp['origin'][1] > 785 and sp['text'].strip():
                    out.append(sp)
    return out


def main():
    if not os.path.isfile(PDF):
        print('找不到 PDF:', PDF)
        return 1
    doc = pymupdf.open(PDF)

    # 页数 / 页面尺寸
    check(doc.page_count == N_PAGES, '页数=%d（应为 169）' % doc.page_count)
    bad_rect = [i + 1 for i, p in enumerate(doc)
                if abs(p.rect.width - PAGE_W) > 0.05 or abs(p.rect.height - PAGE_H) > 0.05]
    check(not bad_rect, '页面尺寸不是 595.32x841.92: 页 %s' % bad_rect[:10])

    # 字体
    fonts = set()
    for p in doc:
        for f in p.get_fonts():
            fonts.add(f[3].split('+')[-1])
    check(fonts <= FONTS, '出现非更纱黑体字体: %s' % sorted(fonts - FONTS))
    check(FONTS <= fonts, '缺字体: %s' % sorted(FONTS - fonts))

    # 链接
    total_links = sum(len(p.get_links()) for p in doc)
    check(total_links >= 412, '链接总数=%d（应 ≥412：196 图目录 + ≥216 交叉引用/脚注/外链）' % total_links)
    ext_links = [l for pg in doc for l in pg.get_links() if l.get('uri')]
    check({l['uri'] for l in ext_links} == {l['uri'] for pg in pymupdf.open(os.path.join(os.path.dirname(HERE), 'IBCS_Standards_2.0.pdf')) for l in pg.get_links() if l.get('uri')},
          'R50 外链未覆盖英文版全部 URL')
    check(all(1 <= l.get('page', -1) + 1 <= 169 for pg in doc for l in pg.get_links()
              if l.get('page') is not None), 'R50 存在越界内部链接')
    for pn, want in LINK_COUNTS.items():
        got = len(doc[pn - 1].get_links())
        check(got == want, 'p%d 链接数=%d（应为 %d）' % (pn, got, want))

    figure_rows = {pn: list(figure_directory_rows(doc[pn - 1])) for pn in LINK_COUNTS}
    figure_labels = {
        pn: [f'图 {code}：{title} {target}' for code, title, target in rows]
        for pn, rows in figure_rows.items()
    }
    for pn, rows in figure_rows.items():
        page = doc[pn - 1]
        digits = [pymupdf.Rect(w[:4]) for w in page.get_text('words')
                  if w[4].isdigit() and 90 < w[1] < 740 and w[2] > 400]
        expected_x = 449.90 if pn % 2 else 421.60
        check(len(digits) == len(rows) and all(abs(box.x1 - expected_x) < 0.15 for box in digits),
              'R109 p%d 图目录页码未右对齐' % pn)

    # 封面 p1 行距（R12）：中文全角字面 52pt，不得沿用英文 42–44pt 行距（会压字）
    p1 = {}
    for bl in doc[0].get_text('dict')['blocks']:
        if bl['type'] != 0:
            continue
        for ln in bl['lines']:
            for sp in ln['spans']:
                t = sp['text'].strip()
                if t:
                    p1[t] = (round(sp['origin'][1], 2), round(sp['size'], 2))
    for t, y in (('国际', 228.0), ('商业', 284.0), ('沟通', 340.0), ('标准 2.0', 396.0)):
        check(t in p1 and abs(p1[t][0] - y) < 0.3 and abs(p1[t][1] - 52.0) < 0.05,
              'p1 %s y/字号异常: %s（应 y=%.1f, 52.00）' % (t, p1.get(t), y))
    big_y = [p1[k][0] for k in ('国际', '商业', '沟通', '标准 2.0') if k in p1]
    check(len(big_y) == 4 and all(abs((b - a) - 56.0) < 0.3 for a, b in zip(big_y, big_y[1:])),
          'p1 大标题基线间隔应 56pt: %s' % big_y)
    for t, y in (('撰写有说服力的商业报告', 430.3), ('基于 ISO 24896 符号表示法', 458.3),
                 ('由 Rolf Hichert、Jürgen Faisst', 748.2), ('及 IBCS 协会其他贡献者共同编纂', 776.2)):
        check(t in p1 and abs(p1[t][0] - y) < 0.3,
              'p1 %r y=%.2f（应 %.1f）' % (t, p1[t][0] if t in p1 else -1, y))
    check(abs(p1.get('基于 ISO 24896 符号表示法', (0,))[0] - p1.get('撰写有说服力的商业报告', (0,))[0] - 28.0) < 0.3,
          'p1 副标题行距应 28pt')
    check(abs(p1.get('及 IBCS 协会其他贡献者共同编纂', (0,))[0] - p1.get('由 Rolf Hichert、Jürgen Faisst', (0,))[0] - 28.0) < 0.3,
          'p1 署名行距应 28pt')

    # 版权页 p2（R13）：ISBN/原出版行已删，替换为译者署名；版权与许可声明必须保留
    p2 = [(sp['text'].strip(), round(sp['origin'][1], 2), round(sp['bbox'][0], 1), round(sp['size'], 2))
          for bl in doc[1].get_text('dict')['blocks'] if bl['type'] == 0
          for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    p2_txt = ' '.join(t for t, _, _, _ in p2)
    check('ISBN' not in p2_txt and 'IBCS Media' not in p2_txt, 'p2 仍保留 ISBN/原出版信息')
    credit = [(y, x, sz) for t, y, x, sz in p2 if t.startswith('此中文版由')]
    check(len(credit) == 1 and abs(credit[0][0] - 585.9) < 0.3 and abs(credit[0][1] - 61.6) < 0.2
          and abs(credit[0][2] - 12.0) < 0.02, 'p2 译者署名缺失或位置/字号异常: %s' % credit)
    check(any(t == '此中文版由 YOKI STUDIO 翻译、校对、排版' for t, _, _, _ in p2),
          'p2 译者署名应为「此中文版由 YOKI STUDIO 翻译、校对、排版」')
    cd = [(y, x, sz) for t, y, x, sz in p2 if t == '中文翻译版发布日期：2026-12-31']
    check(len(cd) == 1 and abs(cd[0][0] - 635.82) < 0.2 and abs(cd[0][1] - 61.6) < 0.2
          and abs(cd[0][2] - 12.0) < 0.02,
          'p2 中文版日期 2026-12-31 缺失或位置/字号异常（应为署名块最后一行 y=635.82 x=61.6 12pt）: %s' % cd)
    check(any(t.startswith('版权所有 © 2026 IBCS ASSOCIATION') for t, _, _, _ in p2), 'p2 版权声明丢失')
    check(any('知识共享署名-相同方式共享 4.0 国际许可协议' in t for t, _, _, _ in p2), 'p2 许可声明丢失')
    # R14：许可/商标/网址/日期按英文版拆成 4 行，不得合并
    p2map = {t: (y, x, sz) for t, y, x, sz in p2}
    for key, want_y in (('根据知识共享署名-相同方式共享 4.0 国际许可协议发布。', 684.9),
                        ('IBCS® 是 IBCS Institute 的注册商标。', 700.7),
                        ('www.ibcs.com', 716.7),
                        ('2026-07-02', 732.5)):
        hit = [v for t, v in p2map.items() if t == key]
        check(len(hit) == 1 and abs(hit[0][0] - want_y) < 0.3 and abs(hit[0][1] - 61.6) < 0.2
              and abs(hit[0][2] - 12.0) < 0.02,
              'p2 行 %r 缺失/合并或位置字号异常（应独立一行 y≈%.1f x=61.6 12pt）: %s' % (key, want_y, hit))
    check(not any(('许可协议发布。IBCS' in t) or ('注册商标。www' in t) for t, _, _, _ in p2), 'p2 许可/商标/网址/日期仍挤在同一行')

    # R80 p2 署名与贡献者行
    contrib = [(y, x, sz) for t, y, x, sz in p2 if t == '主要贡献者：ChatGPT 6.2 Sol, DeepSeek V4.1 flash, Hy 4.1 flash']
    check(len(contrib) == 1 and abs(contrib[0][0] - 619.12) < 0.2 and abs(contrib[0][1] - 61.6) < 0.2
          and abs(contrib[0][2] - 12.0) < 0.02,
          'p2 主要贡献者行缺失或位置/字号异常: %s' % contrib)
    check(not any('感谢 DeepSeek 大人' in t for t, _, _, _ in p2), 'p2 仍存旧致谢语')
    check(any(t == '译自 IBCS Standards 2.0 英文版。' and abs(y - 602.42) < 0.2
              for t, y, _, _ in p2), 'p2 译自声明应在署名下一行 y=602.42')
    check(any(t.startswith('版权所有 © 2026 IBCS ASSOCIATION') and abs(y - 664.52) < 0.3
              for t, y, _, _ in p2), 'p2 版权块未随新增行下移')
    # 全篇字号统一（R11）：按英文版语义层级映射。第 1 页封面除外。
    NOMINAL = (9.0, 10.0, 10.5, 11.0, 12.0, 13.0, 14.0, 19.0)
    bad_size = []
    for pn in range(2, N_PAGES + 1):
        for bl in doc[pn - 1].get_text('dict')['blocks']:
            if bl['type'] != 0:
                continue
            for ln in bl['lines']:
                for sp in ln['spans']:
                    t = sp['text'].strip()
                    if not t or sp['origin'][1] > 785:
                        continue
                    if t.isdigit() and abs(sp['size'] - 8.0) < 0.05:
                        continue  # 上标脚注号（如 p4 知识共享许可协议¹，对照英文版 8.04pt）
                    if t.isdigit() and abs(sp['size'] - 6.0) < 0.05:
                        continue  # 脚注条目号上标（R23，对照英文版 6.00pt）
                    if t == '®' and abs(sp['size'] - 6.0) < 0.05:
                        continue  # 目录页 IBCS® 的注册商标号（R22，对照英文版 6.00pt）
                    if min(abs(sp['size'] - v) for v in (NOMINAL + (7.5,) if 163 <= pn <= 166 else NOMINAL)) > 0.03:
                        bad_size.append('p%d %.2f %r' % (pn, sp['size'], t[:10]))
    check(not bad_size, '存在非统一字号（应 ∈ %s）: %s' % (NOMINAL, bad_size[:6]))
    # 正文 12 / 图题 11：以 p34 为基准逐项验证
    def spans_of(pn):
        return [(sp['text'].strip(), sp['size'], '%06x' % sp['color'], sp['origin'][0], sp['origin'][1])
                for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip() and sp['origin'][1] < 785]
    s34 = spans_of(34)
    check(all(abs(sz - 12.0) < 0.02 or abs(sz - 11.0) < 0.02 for _, sz, _, _, _ in s34),
          'p34 只应有正文 12.00 与图题 11.00')
    p34_caption = [x for x in s34 if x[0].startswith('图 UN 2.3：')]
    check(len(p34_caption) == 1 and abs(p34_caption[0][1] - 11.0) < 0.02,
          'p34 图题字号应为 11.00: %s' % (p34_caption[:1],))
    p34_head = [x for x in s34 if x[0] == '图例和类别标签']
    check(len(p34_head) == 1 and abs(p34_head[0][1] - 12.0) < 0.02 and p34_head[0][2] == '000000',
          'p34 小标题应为 12.00 #000000: %s' % (p34_head[:1],))
    p34_body = [x for x in s34 if x[0].startswith('如有可能，不要将图例置于图表外部')]
    check(len(p34_body) == 1 and abs(p34_body[0][1] - 12.0) < 0.02,
          'p34 正文段落应为 12.00: %s' % (p34_body[:1],))

    # 重排校验（R11）：不得有正文越出右缘 540；p3/p7/p31 等折行位置正确
    over = [(pn, round(sp['bbox'][2], 1), sp['text'][:16])
            for pn in range(1, N_PAGES + 1)
            for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
            for ln in bl['lines'] for sp in ln['spans']
            if sp['text'].strip() and sp['origin'][1] < 785 and sp['bbox'][2] > 540.0]
    check(not over, '正文越出右缘 540: %s' % over[:6])
    def has(pn, txt, size, x=None, y=None, tol=0.5):
        for t, sz, _, x0, y0 in spans_of(pn):
            if txt in t and abs(sz - size) < 0.02 and (x is None or abs(x0 - x) < 0.15) \
               and (y is None or abs(y0 - y) < tol):
                return True
        return False
    check(has(3, '表示。', 12.0, x=191.1, y=431.6), 'p3 溢出句未折成两行')
    # 全篇脚注号上标（R17 p4，R18 推广）：1–16 均为独立 8.00pt span，基线较所在正文上抬 4.6pt，且不得与正文同字号连写
    FN_MARK = {4: ['1'], 7: ['2', '3'], 8: ['4', '5', '6', '7', '8', '9', '10'],
               15: ['11', '12'], 16: ['13'], 24: ['14'], 105: ['15'], 137: ['16']}
    sups_found = {}
    inline_bad = []
    for pn in range(2, N_PAGES + 1):
        psp = [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
        for sp in psp:
            t = sp['text'].strip()
            y0 = sp['bbox'][1]
            if abs(sp['size'] - 8.0) < 0.05 and t.isdigit() and 60 < y0 < 740 and sp['origin'][1] < 680:
                sups_found.setdefault(pn, []).append(sp)
                ok_raise = any(abs(o['size'] - 12.0) < 0.05 and abs((sp['origin'][1] + 4.6) - o['origin'][1]) < 0.3
                               and o['bbox'][0] <= sp['bbox'][0] + 0.5 and abs(o['color'] - sp['color']) == 0
                               for o in psp if 60 < o['bbox'][1] < 740 and o['origin'][1] < 680)
                if not ok_raise:
                    inline_bad.append('p%d %r 基线/颜色未与正文匹配' % (pn, t))
            if 60 < y0 < 680 and sp['origin'][1] < 680 and abs(sp['size'] - 12.0) < 0.05:
                for m in re.finditer(r'([\u4e00-\u9fff”])(' + '|'.join(str(i) for i in range(1, 17)) + r')(?=[。，、；：）])', sp['text']):
                    inline_bad.append('p%d 同字号脚注号 %r' % (pn, m.group(0)))
    got = {pn: sorted((x['text'].strip() for x in v), key=int) for pn, v in sups_found.items()}
    check(got == FN_MARK, '脚注号上标分布不符: %s' % {k: got.get(k) for k in set(got) | set(FN_MARK) if got.get(k) != FN_MARK.get(k)})
    BODY12 = [sp['text'] for pn in range(2, N_PAGES + 1) for bl in doc[pn - 1].get_text('dict')['blocks']
              if bl['type'] == 0 for ln in bl['lines'] for sp in ln['spans']
              if abs(sp['size'] - 12.0) < 0.05 and 60 < sp['bbox'][1] < 740]
    for bad in ('协议1', '语义2。', 'Playfair5', 'Brinton6', 'Zelazny7', 'Tufte8', 'Few9', 'Faisst10', 'Faisst14',
                '研究11', '表示法”12', '墨水比13', '更优15', '写道16'):
        if any(bad in t for t in BODY12):
            inline_bad.append('仍见同字号脚注号 %r' % bad)
    check(not inline_bad, '脚注号未按上标排版: %s' % inline_bad[:6])
    # p3 原则块对齐（R15/R83/R84）：7 个标签 x=120.4 橙色 #ff6600（R84 加 SUCCESS 对应字母）、说明 x=191.1 灰、基线等距 33.6
    p3s = [sp for bl in doc[2].get_text('dict')['blocks'] if bl['type'] == 0
           for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    labels = ['S 简化', 'U 统一', 'C 校验', 'C 凝练', 'E 表达', 'S 结构化', 'S 阐明']
    for i, lab in enumerate(labels):
        hit = [sp for sp in p3s if sp['text'].strip() == lab]
        want_y = 384.21 + 33.6 * i
        check(len(hit) == 1 and abs(hit[0]['bbox'][0] - 120.4) < 0.2
          and abs(hit[0]['origin'][1] - want_y) < 0.2 and hit[0]['color'] == 0xff6600,
          'p3 标签 %s 位置/颜色异常（R83 应为橙色 #ff6600）: %s' % (lab, [(round(h['bbox'][0],1), round(h['origin'][1],1), '%06x'%h['color']) for h in hit]))
        ds = [sp for sp in p3s if sp['color'] == 0x4b4d4f and abs(sp['bbox'][0] - 191.1) < 0.2
              and abs(sp['origin'][1] - want_y) < 0.3 and sp['size'] > 11.9]
        check(len(ds) >= 1, 'p3 %s 的说明文字未与说明列(191.1)同基线(%.1f)对齐' % (lab, want_y))
    for sp in p3s:
        if sp['text'].strip() in labels and sp['color'] != 0xff6600:
            check(False, 'p3 标签 %s 应为橙色 #ff6600' % sp['text'])
    p3_comp = [sp for sp in p3s if sp['text'].strip() == '构图']
    check(len(p3_comp) == 1 and abs(p3_comp[0]['origin'][1] - 548.7) < 0.2,
          'p3 竖排标签“构图”未居中到构图箭头: %s' % [round(sp['origin'][1],1) for sp in p3_comp])
    check(not any(t in sp['text'] for sp in p3s for t in ('简化 避免杂乱', '凝练 提高', '结构化 组织')),
          'p3 原则标签仍与说明合并在一行')
    all_txt = [sp['text'].strip() for pg in doc for bl in pg.get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    check(has(7, 'ISO/IEC 11179-3:2023, 3.2.36', 9.0, y=704.8), 'p7 脚注 2 未按英文写法（逗号+空格）')
    check(has(7, '（最后访问日期：2025-08-22）', 9.0, y=723.86), 'p7 脚注 3 访问日期未按 ISO 格式单列一行')
    check(not any('最后打开于' in t for t in all_txt), 'p7 脚注仍写“最后打开于”')

    # R19 p4–p7：段距规则、禁则、颜色漂移、p6 标题拆分、p5 粗体引导词、p4/p7 脚注
    NO_START_CH = '，。、；：？！）》」』”’…%'
    bad_gap, bad_start = [], []
    for pn in (4, 5, 6, 7):
        pg = doc[pn - 1]
        ys = sorted(set(round(sp['origin'][1], 2) for bl in pg.get_text('dict')['blocks'] if bl['type'] == 0
                      for ln in bl['lines'] for sp in ln['spans']
                      if sp['text'].strip() and 100 < sp['origin'][1] < 690 and abs(sp['size'] - 12.0) < 0.05))
        for a, b in zip(ys, ys[1:]):
            g = b - a
            if min(abs(g - v) for v in (16.02, 17.5, 20.4, 21.8, 24.34, 27.5, 42.7, 43.0)) > 0.1:
                bad_gap.append('p%d %.2f' % (pn, g))
        for bl in pg.get_text('dict')['blocks']:
            if bl['type'] != 0:
                continue
            for ln in bl['lines']:
                t = ''.join(sp['text'] for sp in ln['spans']).strip()
                if t and 100 < ln['bbox'][1] < 690 and t[0] in NO_START_CH:
                    bad_start.append('p%d %r' % (pn, t[:8]))
    check(not bad_gap, 'p4-p7 段距不符合统一规则（16.02/17.5/20.4/21.8/24.3/27.5/42.7/43.0）: %s' % bad_gap[:6])
    check(not bad_start, 'p4-p7 仍有行首禁则标点: %s' % bad_start[:6])

    drift = [(pn, sp['text'][:8]) for pn in range(1, N_PAGES + 1)
             for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
             for ln in bl['lines'] for sp in ln['spans'] if sp['color'] == 0x374151]
    check(not drift, '仍存在 #374151 颜色漂移: %s' % drift[:6])

    p6_lines = [''.join(sp['text'] for sp in ln['spans']) for bl in doc[5].get_text('dict')['blocks']
                if bl['type'] == 0 for ln in bl['lines']]
    check(not any('视觉元素 视觉元素' in t or '视觉元素视觉元素是' in t for t in p6_lines),
          'p6 小标题“视觉元素”仍与正文合并在同一行')
    check(has(6, '视觉元素', 12.0, x=61.6) and any(t == '视觉元素' for t in p6_lines),
          'p6 小标题“视觉元素”未独立成行')
    check(has(4, '供公众使用。其评审与进一步完善', 12.0), 'p4 首段未用 R83 修订译文')
    check(not any('对齐应用' in t for t in all_txt), 'p4 仍见“对齐应用”生硬直译')
    check(has(4, '共享 4.0 国际许可协议', 9.0), 'p4 脚注缺“共享 4.0 国际许可协议”空格写法')

    p5b = [sp['text'].strip() for bl in doc[4].get_text('dict')['blocks'] if bl['type'] == 0
           for ln in bl['lines'] for sp in ln['spans']
           if 'Bold' in sp['font'] and abs(sp['size'] - 12.0) < 0.05 and sp['origin'][1] < 690]
    check(p5b == ['报告与演示文稿：', '信息传达与分析：', '静态与交互式：'],
          'p5 三个粗体引导词缺失/字体不对: %s' % p5b)
    check(has(31, '2026 AC&FC 和 PY', 12.0, x=107.9, y=396.50)
          and has(31, '2023..2025 AC，2026..2030 PL', 12.0, x=107.9, y=412.52)
          and has(31, '或：2023..30 AC&PL', 12.0, x=107.9, y=428.54)
          and has(31, '或：2023..30', 12.0, x=107.9, y=444.56)
          and has(31, '2026 AC 和 PL 和 ΔPL', 12.0, x=107.9, y=460.58)
          and has(31, '或：2026 AC 和 PL', 12.0, x=107.9, y=476.60)
          and has(31, '或：2026', 12.0, x=107.9, y=492.62),
          'p31 情景符号或两组备选续行异常')
    check(has(31, '2026-03..2027-02', 12.0, x=107.9, y=364.5), 'p31 漏掉的示例行 2026-03..2027-02 未补')
    check(has(36, '居中放置，也可以放在堆积段外。', 12.0, y=677.98), 'p36 堆积段说明缺失')
    check(has(82, '并保持样式一致，受众就能更快认出它。', 12.0, y=359.14), 'p82 段落未按 R43 重排')
    # 所有非页脚 span 不得与同页其他 span 重叠（p12 目录旧版紧排已于 R22 重建，不再豁免）
    coll = []
    for pn in range(1, N_PAGES + 1):
        S = [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
             for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
        for i in range(len(S)):
            a = S[i]['bbox']
            for j in range(i + 1, len(S)):
                b = S[j]['bbox']
                ix = min(a[2], b[2]) - max(a[0], b[0])
                iy = min(a[3], b[3]) - max(a[1], b[1])
                if ix > 0.8 and iy > 2.0 and pn not in (1,):
                    coll.append('p%d %r/%r' % (pn, S[i]['text'][:10], S[j]['text'][:10]))
    check(not coll, '存在文字重叠: %s' % coll[:6])

    # 索引页 163–166 清理（R10）：页码分隔统一 ", "（禁全角逗号/顿号夹在页码间）；原则名无空格；误译已改
    idx = [sp['text'].strip() for pn in (163, 164, 165, 166)
           for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
           for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    all_txt = [sp['text'].strip() for pg in doc for bl in pg.get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    check(not any(re.search(r'，\s*(?:\d+|[ivx]+)(?:\s|$)', t) for t in idx), '索引页仍有全角逗号夹页码')
    check(not any(re.search(r'(?:\d|[ivx])\s*、\s*(?:\d|[ivx])', t) for t in idx), '索引页仍有顿号夹页码')
    for bad in ('STRUCTURE 原则', '第 42 卷'):
        check(not any(bad in t for t in all_txt), '仍有未修正文本 %r' % bad)
    check(not any(re.search(r'(?:表达|阐明|凝练|简化)\s+原则', t) for t in all_txt), '原则名仍有多余空格')
    for good in ('表达原则', '阐明原则', '结构化原则', '度量｜数量', '筛选', '结构指数化', '时间序列指数化'):
        check(good in idx, '索引页缺正确条目 %r' % good)

    # 源文件不得残留 textLength/lengthAdjust（R9）
    html_path = os.path.join(HERE, 'IBCS_Standards_2.0_CN.html')
    if os.path.isfile(html_path):
        html = open(html_path, encoding='utf-8').read()
        check('textLength' not in html and 'lengthAdjust' not in html,
              'HTML 源文件仍含 textLength/lengthAdjust')

    banner_count = {}

    for pn in range(1, N_PAGES + 1):
        page = doc[pn - 1]
        spans = footer_spans(page)
        if pn in NO_FOOTER:
            check(not spans, 'p%d 不应有页脚' % pn)
            continue
        check(len(spans) == 1, 'p%d 页脚 span 数=%d（应为 1）' % (pn, len(spans)))
        if not spans:
            continue
        sp = spans[0]
        txt = sp['text']
        x0, x1 = sp['bbox'][0], sp['bbox'][2]
        y = sp['origin'][1]
        color = '%06x' % sp['color']

        # 基础样式
        check(abs(sp['size'] - 9.0) < 0.02, 'p%d 页脚字号=%.2f（应 9.00）' % (pn, sp['size']))
        check('Bold' not in sp['font'], 'p%d 页脚为粗体' % pn)
        check(txt == txt.strip() and '  ' not in txt, 'p%d 页脚有多余空白: %r' % (pn, txt))

        if pn in ROMAN:
            check(txt == ROMAN[pn], 'p%d 罗马页码=%r（应 %r）' % (pn, txt, ROMAN[pn]))
            if pn in ROMAN_RIGHT_X:
                check(abs(x0 - ROMAN_RIGHT_X[pn]) < 0.3, 'p%d 罗马右页 x0=%.2f（应 %.2f）' % (pn, x0, ROMAN_RIGHT_X[pn]))
                check(color == ROMAN_RIGHT_COLOR, 'p%d 罗马右页颜色=%s（应 %s）' % (pn, color, ROMAN_RIGHT_COLOR))
                check(abs(y - 797.0) < 0.15, 'p%d 罗马右页 y=%.2f（应 797.0）' % (pn, y))
            else:
                check(abs(x0 - 61.6) < 0.2, 'p%d 偶数罗马页 x0=%.2f（应 61.6）' % (pn, x0))
                check(color == '000000', 'p%d 偶数罗马页颜色=%s（应 000000）' % (pn, color))
                check(abs(y - 797.2) < 0.15, 'p%d 偶数罗马页 y=%.2f（应 797.2）' % (pn, y))
            continue

        # 正文页：文本格式
        prefix = 'IBCS 2.0 版 > '
        if pn % 2 == 0:
            head = '%d %s' % (pn, prefix)
            check(txt.startswith(head), 'p%d 偶数页页脚应以 %r 开头: %r' % (pn, head, txt))
            banner = txt[len(head):]
            check(abs(x0 - 61.6) < 0.2, 'p%d 偶数页页脚 x0=%.2f（应 61.6）' % (pn, x0))
        else:
            tail = ' %d' % pn
            check(txt.startswith(prefix), 'p%d 奇数页页脚应以 %r 开头: %r' % (pn, prefix, txt))
            check(txt.endswith(tail), 'p%d 奇数页页脚应以页码 %r 结尾: %r' % (pn, tail, txt))
            banner = txt[len(prefix):-len(tail)] if txt.startswith(prefix) and txt.endswith(tail) else ''
            check(abs(x1 - 534.3) < 0.3, 'p%d 右对齐页脚右缘 x1=%.2f（应 534.3）' % (pn, x1))
        check(color == '000000', 'p%d 页脚颜色=%s（应 000000）' % (pn, color))
        check(abs(y - 797.2) < 0.15, 'p%d 页脚 y=%.2f（应 797.2）' % (pn, y))
        check(banner in BANNERS, 'p%d 页脚 banner 不在标准表: %r' % (pn, banner))
        banner_count[banner] = banner_count.get(banner, 0) + 1
        for w in BAD_WORDS:
            if w in txt:
                check(False, 'p%d 页脚含禁用写法 %r: %r' % (pn, w, txt))
        if '术语与参考' in txt and '术语与参考文献' not in txt:
            check(False, 'p%d 页脚应写"术语与参考文献": %r' % (pn, txt))
        check(txt.count('>') == txt.count(' > '), 'p%d 页脚层级符号 " > " 不规范: %r' % (pn, txt))

    # banner 分布
    for b, want in BANNERS.items():
        got = banner_count.get(b, 0)
        check(got == want, 'banner %r 页数=%d（应 %d）' % (b, got, want))
    check(sum(banner_count.values()) == 153, '正文页脚总数=%d（应 153）' % sum(banner_count.values()))

    # R20 p8–p10 贡献者名单保留英文原名（逐项对齐英文版）；p8 脚注第 10 条独立起行
    def _contrib_names(document, pn):
        y0, y1 = {8: (400, 630), 9: (80, 760), 10: (80, 380)}[pn]
        rows = {0: [], 1: []}
        for bl in document[pn - 1].get_text('dict')['blocks']:
            if bl['type'] != 0:
                continue
            for ln in bl['lines']:
                for sp in ln['spans']:
                    t = sp['text'].strip()
                    if t and abs(sp['size'] - 12.0) < 0.05 and y0 < sp['origin'][1] < y1:
                        rows[0 if sp['origin'][0] < 200 else 1].append((sp['origin'][1], sp['origin'][0], t))
        return {c: [t for _, _, t in sorted(v)] for c, v in rows.items()}

    cn_names = {pn: _contrib_names(doc, pn) for pn in (8, 9, 10)}
    en_path = os.path.join(HERE, '..', 'IBCS_Standards_2.0.pdf')
    if os.path.isfile(en_path):
        en_doc = pymupdf.open(en_path)
        en_names = {pn: _contrib_names(en_doc, pn) for pn in (8, 9, 10)}
        for pn in (8, 9, 10):
            for c in (0, 1):
                check(cn_names[pn][c] == en_names[pn][c],
                      'p%d 第%d列贡献者名单与英文原名不符: %s' % (pn, c + 1,
                          [(a, b) for a, b in zip(cn_names[pn][c], en_names[pn][c]) if a != b][:3]))
    cjk = [t for pn in (8, 9, 10) for c in (0, 1) for t in cn_names[pn][c] if re.search(r'[\u4e00-\u9fff]', t)]
    check(not cjk, 'p8–p10 贡献者名单仍含中文音译: %s' % cjk[:6])
    for pn in (8, 9, 10):
        lo, hi = {8: (400, 630), 9: (80, 760), 10: (80, 380)}[pn]
        for c in (0, 1):
            ys = sorted(sp['origin'][1] for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                        for ln in bl['lines'] for sp in ln['spans']
                        if sp['text'].strip() and abs(sp['size'] - 12.0) < 0.05
                        and (sp['origin'][0] < 200) == (c == 0) and lo < sp['origin'][1] < hi)
            gaps = [round(b - a, 2) for a, b in zip(ys, ys[1:])]
            check(all(abs(g - 15.86) < 0.05 for g in gaps),
                  'p%d 第%d列行距不均: %s' % (pn, c + 1, sorted(set(gaps))[:5]))
    p8_fn = sorted([sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                    for ln in bl['lines'] for sp in ln['spans']
                    if sp['text'].strip() and abs(sp['size'] - 9.0) < 0.05 and 640 < sp['origin'][1] < 760],
                   key=lambda x: (x['origin'][1], x['bbox'][0]))
    want8 = [
        (643.28, 'Minto, Barbara：The Pyramid Principle（金字塔原理），第3版，2002'),
        (653.68, 'Playfair, William：The Commercial and Political Atlas（商业与政治图集），1786'),
        (664.08, 'Brinton, Willard Cope：Graphic Methods for Presenting Facts（呈现事实的图形方法），1914'),
        (674.48, 'Zelazny, Gene：Say it with charts（用图表说话），第4版，2001'),
        (684.88, 'Tufte, Edward：The Visual Display of Quantitative Information（定量信息的视觉展示），第2版，2011'),
        (695.28, 'Few, Stephen：Show Me the Numbers（用数字说话），第2版，2012'),
        (705.68, 'Hichert, Rolf 与 Faisst, Jürgen：Solid, outlined, hatched – How visual consistency helps better'),
        (716.08, 'understand reports, presentations and dashboards, 2019'),
        (726.48, '（实心、轮廓、斜线填充——视觉一致性如何帮助更好地理解报告、演示文稿和仪表板）'),
    ]
    got8 = [(sp['origin'][1], sp['text'].strip()) for sp in p8_fn]
    ok8 = len(got8) == len(want8) and all(abs(y - wy) < 0.05 and t == wt for (y, t), (wy, wt) in zip(got8, want8))
    check(ok8, 'p8 脚注排版不符（第10条须独立起行，行距 10.4）: %s' % [(round(y, 2), t[:14]) for y, t in got8][:10])
    p8_fn_num = sorted([sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                        for ln in bl['lines'] for sp in ln['spans']
                        if sp['text'].strip() and abs(sp['size'] - 6.0) < 0.05 and 630 < sp['origin'][1] < 720],
                       key=lambda x: x['origin'][1])
    want_num8 = [('4', 640.28), ('5', 650.68), ('6', 661.08), ('7', 671.48),
                 ('8', 681.88), ('9', 692.28), ('10', 702.68)]
    got_num8 = [(sp['text'].strip(), sp['origin'][1]) for sp in p8_fn_num]
    check(len(got_num8) == len(want_num8) and all(n == wn and abs(y - wy) < 0.05
          for (n, y), (wn, wy) in zip(got_num8, want_num8)),
          'p8 脚注条目号未改为 6pt 上标（应 4–10，基线较正文上抬 3.0）: %s' % [(n, round(y, 2)) for n, y in got_num8])

    # R23 p8 按 R19 规则整页重排（段距/行距/标题空距/无行首标点/URL 不拆）；全篇脚注条目号 6pt 上标；脚注作者名英文原名
    p8_title = [sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() == '致谢' and sp['origin'][1] < 120]
    check(len(p8_title) == 1 and abs(p8_title[0]['origin'][1] - 108.66) < 0.05
          and abs(p8_title[0]['size'] - 14.0) < 0.05 and p8_title[0]['color'] == 0xff6600
          and abs(p8_title[0]['bbox'][0] - 61.6) < 0.1, 'p8 标题「致谢」位置/字号/颜色异常')
    p8_body_spans = [sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                     for ln in bl['lines'] for sp in ln['spans']
                     if sp['text'].strip() and abs(sp['size'] - 12.0) < 0.05 and 120 < sp['origin'][1] < 370]
    p8_ys = sorted(set(round(sp['origin'][1], 2) for sp in p8_body_spans))
    want_ys = [129.06, 145.08, 166.88, 182.90, 198.92, 214.94, 236.74,
               252.76, 274.56, 290.58, 306.60, 322.62, 338.64]
    check(len(p8_ys) == len(want_ys) and all(abs(a - b) < 0.06 for a, b in zip(p8_ys, want_ys)),
          'p8 正文行基线未按 R19 重排: %s' % [(a, b) for a, b in zip(p8_ys, want_ys) if abs(a - b) >= 0.06][:6])
    gaps8 = [round(b - a, 2) for a, b in zip(p8_ys, p8_ys[1:])]
    want_gaps8 = [16.02, 21.8, 16.02, 16.02, 16.02, 21.8, 16.02, 21.8, 16.02, 16.02, 16.02, 16.02]
    check(len(gaps8) == len(want_gaps8) and all(abs(a - b) < 0.06 for a, b in zip(gaps8, want_gaps8)),
          'p8 行距/段距不符（行内 16.02、段间 21.8）: %s' % gaps8)
    p8_line_texts = []
    for bl in doc[7].get_text('dict')['blocks']:
        if bl['type'] != 0:
            continue
        for ln in bl['lines']:
            sps = [sp for sp in ln['spans'] if sp['text'].strip()]
            if not sps:
                continue
            yy = sps[0]['origin'][1]
            t = ''.join(sp['text'] for sp in sps).strip()
            if 120 < yy < 390:
                p8_line_texts.append((yy, t))
    bad8 = [t[:10] for yy, t in p8_line_texts if t and t[0] in NO_START_CH]
    check(not bad8, 'p8 仍有行首禁则标点: %s' % bad8[:6])
    check(any(t.startswith('基于 Barbara Minto') for yy, t in p8_line_texts),
          'p8 首段第二行未改为「基于 Barbara Minto…」起行')
    check(any('通过在 www.ibcs.com/standards 上提出意见' in t for yy, t in p8_line_texts),
          'p8 网址所在句被拆行（应「通过在 www.ibcs.com/standards 上提出意见…」同一行）')
    check(not any('统一 部分' in t for t in all_txt) and has(8, '统一部分的语义层面的原则由', 12.0),
          'p8「统一 部分」多余空格未去掉')
    p8_head = [sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans']
               if sp['text'].strip() == '贡献者（姓氏按字母顺序排列）']
    check(len(p8_head) == 1 and abs(p8_head[0]['origin'][1] - 381.34) < 0.05
          and p8_head[0]['color'] == 0 and abs(p8_head[0]['size'] - 12.0) < 0.05,
          'p8「贡献者」标题位置/颜色异常（应 y=381.34 12pt #000000）')
    if p8_ys and p8_head:
        check(abs(p8_head[0]['origin'][1] - p8_ys[-1] - 42.7) < 0.06,
              'p8「贡献者」标题前空距=%.2f（应 42.7）' % (p8_head[0]['origin'][1] - p8_ys[-1]))
    p8_names = sorted([sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                       for ln in bl['lines'] for sp in ln['spans']
                       if sp['text'].strip() and abs(sp['size'] - 12.0) < 0.05 and 395 < sp['origin'][1] < 630],
                      key=lambda s: s['origin'][1])
    check(len(p8_names) >= 24 and abs(p8_names[0]['origin'][1] - 401.74) < 0.05,
          'p8 名单首行基线=%.2f（应 401.74，标题后 20.4）' % (p8_names[0]['origin'][1] if p8_names else -1))

    # 脚注条目号：全篇 16 条均为 6pt 上标（y=正文基线−3.0，x=61.60/89.90），其后 9pt 正文紧接；
    # 9pt 行首不再带「N 」编号；p15 第 12 条独立；p24 第 14 条不再单独占行
    FN_ENTRIES = {4: [('1', 61.60, 705.38)],
                  7: [('2', 89.90, 704.81), ('3', 89.90, 714.34)],
                  8: [(str(n), 61.60, 643.28 + 10.4 * (n - 4)) for n in range(4, 11)],
                  15: [('11', 89.90, 672.38), ('12', 89.90, 717.78)],
                  16: [('13', 61.60, 715.50)],
                  24: [('14', 61.60, 704.81)],
                  105: [('15', 89.90, 705.38)],
                  137: [('16', 89.90, 715.50)]}
    all6 = []
    fn_bad = []
    for pn in FN_ENTRIES:
        pgsp = [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
        numsp = [sp for sp in pgsp if abs(sp['size'] - 6.0) < 0.05 and sp['text'].strip().isdigit()]
        all6 += [(pn, sp) for sp in numsp]
        body9 = [sp for sp in pgsp if abs(sp['size'] - 9.0) < 0.05 and 600 < sp['origin'][1] < 785]
        for num, x0, by in FN_ENTRIES[pn]:
            hit = [sp for sp in numsp if sp['text'].strip() == num]
            if len(hit) != 1:
                fn_bad.append('p%d 注号 %s 数量=%d' % (pn, num, len(hit)))
                continue
            h = hit[0]
            if abs(h['bbox'][0] - x0) > 0.1 or abs(h['origin'][1] - (by - 3.0)) > 0.08:
                fn_bad.append('p%d 注号 %s 位置 (%.1f,%.1f) 不符' % (pn, num, h['bbox'][0], h['origin'][1]))
            chk = [sp for sp in body9 if abs(sp['origin'][1] - by) < 0.08 and abs(sp['bbox'][0] - h['bbox'][2]) < 0.15
                   and sp['text'].strip()]
            if not chk:
                fn_bad.append('p%d 注号 %s 后正文未紧接 9pt' % (pn, num))
        old_inline = [sp['text'].strip() for sp in body9 if re.match(r'^\d+ \S', sp['text'].strip())]
        if old_inline:
            fn_bad.append('p%d 仍有 9pt 跟排编号: %s' % (pn, old_inline[:2]))
    check(len(all6) == 16 and all(sp['color'] == 0x4b4d4f and 'Bold' not in sp['font'] for _, sp in all6),
          '脚注条目号 6pt 上标数量/颜色异常: %d' % len(all6))
    check(not fn_bad, '脚注条目号排版不符: %s' % fn_bad[:8])
    check(not any('2019 12' in t for t in all_txt), 'p15 脚注 12 编号仍粘在第 11 条末尾')
    check(not any(sp['text'].strip() == '14' and abs(sp['size'] - 9.0) < 0.05 for sp in
                  [sp for bl in doc[23].get_text('dict')['blocks'] if bl['type'] == 0
                   for ln in bl['lines'] for sp in ln['spans']]),
          'p24 脚注 14 编号仍单独占行')
    check(has(24, 'Hichert, Rolf 与 Faisst, Jürgen：', 9.0), 'p24 脚注 14 作者名未按英文原名')
    check(has(16, 'Tufte, Edward：The Visual Display of Quantitative Information', 9.0)
          and has(16, '（定量信息的视觉展示）', 9.0), 'p16 脚注 13 作者名未按英文原名')
    check(has(137, 'Brinton, Willard C.：Graphic Methods for Presenting Facts', 9.0)
          and has(137, '（呈现事实的图形方法）', 9.0), 'p137 脚注 16 作者名未按英文原名')
    # R90 同一本书在三处脚注均列中英双题名。
    check(all(has(page, 'The Visual Display of Quantitative Information', 9.0)
              and has(page, '（定量信息的视觉展示）', 9.0) for page in (8, 16, 105)),
          'Tufte 脚注缺少中英双题名（p8/p16/p105）')
    check(not any('视觉显示' in t for t in all_txt), '仍存在 Tufte 书名旧译「视觉显示」')
    # R27 p16 译文修订 + 消除孤立「。」行
    check(has(16, '凡无助于理解报告的元素，如图片、背景和徽标，都应省略。', 12.0)
          and not has(16, '尽可能避免无助于理解报告', 12.0),
          'p16 SI 1 译文应为「凡无助于理解报告的元素，如图片、背景和徽标，都应省略。」')
    check(has(16, '避免使用这些元素。', 12.0) and not any(
        sp['text'].strip() == '。' for bl in doc[15].get_text('dict')['blocks'] if bl['type'] == 0
        for ln in bl['lines'] for sp in ln['spans']),
          'p16 SI 1.1 应为「避免使用这些元素。」且不得再有孤立「。」行')
    check(has(16, '任何类型的背景颜色或图案都会使内容更难阅读。', 12.0),
          'p16 SI 1.2 句子应完整同行「任何类型的背景颜色或图案都会使内容更难阅读。」')
    # R28 p17 SI 1.3 译文修订
    # R30 p19 底图 p019.svg 中残留的英文碎片「LS」（SI 3.1 标题右侧）已用白块遮盖，渲染须为空白
    pix30 = doc[18].get_pixmap(dpi=144, clip=pymupdf.Rect(432, 470, 460, 500))
    _nw30 = sum(1 for i in range(0, len(pix30.samples), pix30.n)
                if min(pix30.samples[i], pix30.samples[i + 1], pix30.samples[i + 2]) < 235)
    check(_nw30 == 0, 'p19 SI 3.1 标题右侧仍有非白像素（疑似残留「LS」，应遮盖为空白）: %d' % _nw30)
    check('<rect x="430.0" y="466.5" width="45.0" height="40.0" fill="#ffffff"/>' in
          open(os.path.join(HERE, 'assets', 'p019.svg'), encoding='utf-8').read(),
          'p019.svg 缺少遮盖「LS」的白色矩形（R30）')
    # R29 p18 SI 2.2 末句句号归行末，消除孤立「。」行
    check(has(18, '因此，颜色应仅用于传达分析含义，不得用于装饰目的。', 12.0)
          and not any(sp['text'].strip() == '。' for bl in doc[17].get_text('dict')['blocks'] if bl['type'] == 0
                      for ln in bl['lines'] for sp in ln['spans']),
          'p18 SI 2.2 末句应以「…不得用于装饰目的。」收尾且无孤立「。」行')
    check(has(17, '幻灯片和其他视觉元素中的动画，如果没有实际用途，也无助于传达关键信息，', 12.0)
          and has(17, '就只会分散注意力，让人困惑。', 12.0)
          and not has(17, '就没有用处', 12.0) and not any('动画演示幻灯片' in t and '使用' not in t for t in all_txt),
          'p17 SI 1.3 动画段译文或断行异常')
    for pn in (8, 16, 24, 137):
        ft = ''.join(sp['text'] for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                     for ln in bl['lines'] for sp in ln['spans']
                     if sp['text'].strip() and abs(sp['size'] - 9.0) < 0.05 and 600 < sp['origin'][1] < 785)
        for w in ('希切特', '塔夫特', '布林顿'):
            check(w not in ft, 'p%d 脚注仍见中文音译作者名 %r' % (pn, w))

    # R31 p24 整页重排（R19 规则：行距 16.02 / 段间 21.8 / 自标题下 20.4 起连续流排）+ 去「统一 仍是」空格 + 脚注 14 改「斜线填充」
    p24_spans = [sp for bl in doc[23].get_text('dict')['blocks'] if bl['type'] == 0
                 for ln in bl['lines'] for sp in ln['spans']
                 if sp['text'].strip() and abs(sp['size'] - 12.0) < 0.05 and 120 < sp['origin'][1] < 500]
    p24_ys = sorted(set(round(sp['origin'][1], 2) for sp in p24_spans))
    want_ys24 = [129.06, 145.08, 166.88, 182.90, 204.70, 220.72, 236.74, 258.54, 274.56,
                 290.58, 306.60, 328.40, 344.42, 360.44, 376.46, 392.48, 414.28, 430.30,
                 446.32, 462.34]
    check(len(p24_ys) == len(want_ys24) and all(abs(a - b) < 0.06 for a, b in zip(p24_ys, want_ys24)),
          'p24 正文行基线未按 R19 重排: %s' % [(a, b) for a, b in zip(p24_ys, want_ys24) if abs(a - b) >= 0.06][:6])
    gaps24 = [round(b - a, 2) for a, b in zip(p24_ys, p24_ys[1:])]
    want_gaps24 = [16.02, 21.8, 16.02, 21.8, 16.02, 16.02, 21.8, 16.02, 16.02, 16.02,
                   21.8, 16.02, 16.02, 16.02, 16.02, 21.8, 16.02, 16.02, 16.02]
    check(len(gaps24) == len(want_gaps24) and all(abs(a - b) < 0.06 for a, b in zip(gaps24, want_gaps24)),
          'p24 行距/段距不符（行内 16.02、段间 21.8）: %s' % gaps24)
    p24_lines = []
    for bl in doc[23].get_text('dict')['blocks']:
        if bl['type'] != 0:
            continue
        for ln in bl['lines']:
            sps = [sp for sp in ln['spans'] if sp['text'].strip()]
            if not sps:
                continue
            yy = sps[0]['origin'][1]
            t = ''.join(sp['text'] for sp in sps).strip()
            if 120 < yy < 500:
                p24_lines.append((yy, t))
    bad24 = [t[:10] for _, t in p24_lines if t and t[0] in NO_START_CH]
    check(not bad24, 'p24 仍有行首禁则标点: %s' % bad24[:4])
    check(any(t.startswith('随着 ISO 24896《商业报告符号表示法》的发布') for _, t in p24_lines)
          and not any(t.strip() == '随着 ISO' for _, t in p24_lines),
          'p24 第 4 段断行仍把「ISO 24896」拆开（「随着 ISO」不得独立成行）')
    check(any('ISO 24896 对文本元素、图表、表格、业务维度、比较和' in t for _, t in p24_lines),
          'p24「ISO 24896 对文本元素…」应同行')
    check(has(24, '统一仍是应用语义化符号表示法的实用指南', 12.0)
          and not any('统一 仍是' in t for _, t in p24_lines),
          'p24「统一 仍是」多余空格未去掉')
    check(p24_spans and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in p24_spans), 'p24 正文行超出右缘 506.3')
    check(has(24, '实心、轮廓、斜线填充——视觉一致性', 9.0)
          and has(8, '实心、轮廓、斜线填充——视觉一致性', 9.0)
          and not any('实心、轮廓、阴影——' in t for t in all_txt),
          'p24/p8 脚注 14/10（同篇 Hichert & Faisst 文献）「hatched」应译「斜线填充」而非「阴影」')
    check(all(sp['bbox'][2] <= 534.3 + ITALIC_PAD for bl in doc[23].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip() and 690 < sp['origin'][1] < 740),
          'p24 脚注区超右缘 534.3')

    # R32 p25–p27 译文修订 + R19 整页重排（满行折行、禁则、不拆 ISO 8601 / SI 5.2 / UN 3.3 / ISO 24896；示例还原 kEUR/mEUR/bEUR）
    R32 = {
        25: ([106.90, 122.92, 186.01, 202.03, 218.05, 234.07, 297.18, 313.20, 334.99, 351.01,
              579.19, 600.98, 617.00, 633.02, 654.82], 534.35),
        26: ([127.98, 144.00, 347.22, 363.23, 385.03, 401.05, 422.85, 438.87, 460.66, 476.68,
              492.70, 514.51, 536.31, 581.31, 597.33, 619.13, 635.14], 506.35),
        27: ([106.90, 122.92, 138.94, 160.73, 182.53, 204.33, 249.33, 265.35, 287.16, 303.18,
              348.16, 364.20, 385.99, 402.01, 465.11, 481.13, 502.93, 518.95, 582.05, 598.07], 534.35),
    }
    for pn, (want, xmax) in R32.items():
        sp12 = [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() and abs(sp['size'] - 12.0) < 0.05 and sp['color'] == 0x4b4d4f
                and 90 < sp['origin'][1] < 700]
        ys = sorted(set(round(sp['origin'][1], 2) for sp in sp12))
        check(len(ys) == len(want) and all(abs(a - b) < 0.06 for a, b in zip(ys, want)),
              'p%d 正文行基线未按 R19 重排: %s' % (pn, [(a, b) for a, b in zip(ys, want) if abs(a - b) >= 0.06][:4]))
        check(all(sp['bbox'][2] <= xmax + ITALIC_PAD for sp in sp12),
              'p%d 正文越出右缘 %.1f: %s' % (pn, xmax, [round(sp['bbox'][2], 1) for sp in sp12 if sp['bbox'][2] > xmax][:4]))
        lines = [''.join(sp['text'] for sp in ln['spans']).strip()
                 for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                 for ln in bl['lines'] if ln['spans'] and 90 < ln['spans'][0]['origin'][1] < 700]
        bad = [t[:12] for t in lines if t and t[0] in NO_START_CH]
        check(not bad, 'p%d 仍有行首禁则标点: %s' % (pn, bad[:4]))
        check(not [t[-8:] for t in lines if t and t[-1] in '（《「『“‘('], 'p%d 仍有行尾悬空开括号' % pn)
    check(has(25, 'UN 1 统一术语', 14.0) and has(25, 'UN 1.1 统一术语和缩写', 13.0)
          and not any('统一 统一' in t for t in all_txt),
          'p25 应使用「统一术语」「统一术语和缩写」，且不得重复「统一」')
    check(has(25, '图 UN 1.1：统一术语和缩写', 11.0) and not any('缩略语' in t for t in all_txt),
          'p25「缩略语」未统一为「缩写」或图题未改')
    check(has(25, '据此，本章内容按 ISO 24896 第 4 条编排。', 12.0)
          and has(25, '每一节先体现标准规定的要求，然后在', 12.0)
          and has(25, '将所有术语和缩写统一、汇编并说明', 12.0)
          and not any('第 4' == t.strip() or t.strip() == '条组织。' for t in all_txt),
          'p25 译文修订（据此…第 4 条编排 / 修订统一汇编句）缺失')
    check(has(26, 'UN 1.2 统一数字、单位与日期', 13.0) and has(26, '例如 1.234.567,00（DEU）', 12.0)
          and has(26, '另见简化规则 SI 5.2', 12.0),
          'p26 标题空格 / 「例如 1.234…」/「另见简化规则」修订缺失')
    p26txt = [sp['text'].strip() for bl in doc[25].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    check(has(26, 'ISO 24896 要求组织内统一数字格式、单位和日期表示法。', 12.0)
          and not any(t == 'ISO 24896' for t in p26txt),
          'p26「ISO 24896」仍独立成行')
    check(has(26, 'ISO 4217 提供了一组三字母货币缩写', 12.0)
          and not any('三字母缩写的货币缩写' in t for t in all_txt),
          'p26「ISO 4217」句译文未修（应「提供了一组三字母货币缩写」）')
    p2627 = [sp['text'].strip() for pn in (26, 27)
             for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
             for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    check(not any('度量前缀' in t for t in p2627) and any('公制前缀' in t for t in p2627),
          'p26/p27「度量前缀」未统一为「公制前缀」')
    check(not any('另见 ' in t for t in p2627 + [sp['text'].strip() for bl in doc[24].get_text('dict')['blocks']
                                               if bl['type'] == 0 for ln in bl['lines'] for sp in ln['spans']]),
          'p25–p27 仍有「另见 」多余空格')
    check(has(27, '1 kEUR = 1 000 EUR', 12.0) and has(27, '1 mEUR = 1 000 000 EUR', 12.0)
          and has(27, '1 bEUR = 1 000 000 000 EUR', 12.0)
          and not any(k in t for t in p2627 for k in ('千欧元', '百万欧元', '十亿欧元'))
          and not any(t.strip().startswith('千欧元') for t in p2627),
          'p27 货币前缀示例未还原为 1 kEUR/mEUR/bEUR 与三位分组写法')
    p27txt = [sp['text'].strip() for bl in doc[26].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip()]
    check(has(27, '建议使用 ISO 8601，这是一项涵盖日期和时间相关', 12.0)
          and not any(t.startswith('8601') for t in p27txt),
          'p27「ISO 8601」仍被拆行')
    check(has(27, '将在统一规则 UN 3.3', 12.0) and has(27, '“统一时间段”中讨论。', 12.0)
          and not any('统一 规则' in t for t in p2627)
          and not any(t.startswith('3.3') for t in p27txt + p26txt),
          'p27「统一规则 UN 3.3」空格 / UN 3.3 拆行未修')
    check(has(27, '（另见阐明章），其位置和布局始终一致时', 12.0)
          and not any('阐明 章' in t or t.startswith('章）') for t in p27txt),
          'p27「另见阐明章」空格 / 拆行未修')
    check(has(27, '文本元素用来描述视觉元素，以便更好地理解。', 12.0)
          and has(27, 'IBCS 通过为商业报告中所有重复出现的文本组件定义一致的布局和使用', 12.0),
          'p27 文本元素段译文修订缺失')

    # R33 p28 断行修复：交叉引用「（见图 UN 2.1-1）」不拆行、去「见 图」空格；跨页断句「标题必须纯粹 / 描述性…注释。」合并回 p28，p29 仅余独立句
    def _p_lines(pn, lo, hi):
        out = []
        for bl in doc[pn - 1].get_text('dict')['blocks']:
            if bl['type'] == 0:
                for ln in bl['lines']:
                    sps = [sp for sp in ln['spans'] if sp['text'].strip()]
                    if sps and lo < sps[0]['origin'][1] < hi:
                        out.append((round(sps[0]['origin'][1], 2), ''.join(sp['text'] for sp in sps).strip(),
                                    round(max(sp['bbox'][2] for sp in sps), 2), sps[0]['size']))
        out.sort()
        return out
    p28_a = [(y, t) for y, t, x2, sz in _p_lines(28, 250, 310) if abs(sz - 12.0) < 0.05]
    check(len(p28_a) == 4 and all(abs(a - b) < 0.06 for a, b in zip([y for y, _ in p28_a], [256.01, 272.03, 288.05, 304.07])),
          'p28 第 1 段行基线不符: %s' % [y for y, _ in p28_a])
    check(len(p28_a) == 4 and '（见图 UN 2.1-1）' in p28_a[1][1]
          and not any(t.endswith('UN') or t.startswith('2.1-1') for _, t in p28_a)
          and not any('见 图' in t for _, t in p28_a),
          'p28 交叉引用「（见图 UN 2.1-1）」仍被拆行或残留「见 图」空格: %s' % [t[-14:] for _, t in p28_a])
    p28_b = [(y, t) for y, t, x2, sz in _p_lines(28, 660, 720) if abs(sz - 12.0) < 0.05]
    check(len(p28_b) == 3 and all(abs(a - b) < 0.06 for a, b in zip([y for y, _ in p28_b], [671.79, 687.81, 703.83]))
          and any('标题必须纯粹描述性' in t for _, t in p28_b)
          and any(t.endswith('如解释、结论或主张。这些内容保留给关键信息和注释。') for _, t in p28_b)
          and not any(t.endswith('标题必须纯粹') for _, t in p28_b),
          'p28「标题必须纯粹描述性…注释。」未合并回本页: %s' % [t[-12:] for _, t in p28_b])
    p28_12 = [x2 for y, t, x2, sz in _p_lines(28, 90, 780) if abs(sz - 12.0) < 0.05]
    check(p28_12 and max(p28_12) <= 506.35 + ITALIC_PAD, 'p28 正文超右缘 506.3: %s' % [x for x in p28_12 if x > 506.35][:4])
    p29_top = [(y, t) for y, t, x2, sz in _p_lines(29, 90, 140) if abs(sz - 12.0) < 0.05]
    check(len(p29_top) == 1 and abs(p29_top[0][0] - 106.62) < 0.06
          and p29_top[0][1] == '在整个组织内统一标题的结构、布局和位置。'
          and not has(29, '描述性，不得包含任何评价性内容', 12.0)
          and not has(29, '和注释。', 12.0)
          and sum('标题必须纯粹描述性' in t for t in all_txt) == 1,
          'p29 首段（描述性…和注释。）未迁回 p28 或首行未上移: %s' % p29_top)

    # R34 p30 补度量名加粗 + p31 整页 R19 重排（补漏项/项目符号/修断行）+ p32 恢复三行制与加粗映射
    def _spans(pn, lo=90, hi=790):
        return [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() and lo < sp['origin'][1] < hi and abs(sp['size'] - 12.0) < 0.05]
    p30_bold = [sp['text'].strip() for sp in _spans(30) if 'Bold' in sp['font']]
    check(p30_bold == ['净销售额', '净销售额', '利润率', '员工人数', '损益表', 'ROI 树', '平衡计分卡',
                       '净销售额', '净销售额*', '营业利润额', '营业利润额*', '利润', '净销售额', '净销售额',
                       '利润', '员工人数', '毛利额', '净销售额', '员工人数', '员工人数', '净销售额'],
          'p30 度量名加粗与英文版 21 处不符: %s' % p30_bold)
    check(all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in _spans(30)), 'p30 正文超出右缘 506.3')
    p31_sp = _spans(31)
    p31_body = [sp for sp in p31_sp if sp['text'].strip() != '•']
    want31 = [106.90, 127.30, 143.32, 165.12, 181.14, 197.16, 218.96, 240.76, 256.78, 272.80,
              288.82, 304.84, 326.64, 348.44, 364.46, 380.48, 396.50, 412.52, 428.54, 444.56, 460.58, 476.60, 492.62,
              514.42, 530.44, 546.46, 562.48, 584.28, 600.30, 616.32, 632.34]
    check(len(p31_body) == len(want31) and all(abs(a - b) < 0.06 for a, b in zip(sorted(round(sp['origin'][1], 2) for sp in p31_body), want31)),
          'p31 正文行基线未按 R19 重排: %s' % [round(sp['origin'][1], 2) for sp in p31_body])
    p31_ys = sorted(set(round(sp['origin'][1], 2) for sp in p31_sp if sp['text'].strip() != '•'))
    gaps31 = [round(b - a, 2) for a, b in zip(p31_ys, p31_ys[1:])]
    check(all(any(abs(g - v) < 0.06 for v in (16.02, 21.8, 20.4)) for g in gaps31),
          'p31 行距/段距不符（16.02/21.8/20.4）: %s' % [g for g in gaps31 if not any(abs(g - v) < 0.06 for v in (16.02, 21.8, 20.4))])
    p31_bul = [sp for sp in p31_sp if sp['text'].strip() == '•']
    check(len(p31_bul) == 6 and all(abs(sp['origin'][0] - 89.9) < 0.15 for sp in p31_bul)
          and all(abs(sp['origin'][1] - y) < 0.06 for sp, y in zip(sorted(p31_bul, key=lambda s: s['origin'][1]), [348.44, 364.46, 380.48, 396.50, 412.52, 460.58])),
          'p31 示例列表项目符号数量/位置不符')
    p31_lines = [''.join(sp['text'] for sp in ln['spans']).strip()
                 for bl in doc[30].get_text('dict')['blocks'] if bl['type'] == 0
                 for ln in bl['lines'] if ln['spans'] and 90 < ln['spans'][0]['origin'][1] < 700]
    check(not [t[:10] for t in p31_lines if t and t[0] in NO_START_CH],
          'p31 仍有行首禁则标点: %s' % [t[:10] for t in p31_lines if t and t[0] in NO_START_CH][:4])
    check(not [t[-8:] for t in p31_lines if t and t[-1] in '（《「『“‘('],
          'p31 仍有行尾悬空开括号')
    check(all(sp['bbox'][2] <= 534.3 + ITALIC_PAD for sp in p31_sp) and 'Bold' not in ''.join(sp['font'] for sp in p31_sp),
          'p31 越右缘 534.3 或出现多余加粗')
    check(any('2026-03..2027-02' in t for t in p31_lines)
          and any('前 8 个月' in t for t in p31_lines)
          and any('后 4 个月' in t for t in p31_lines)
          and any('全部 12 个月' in t for t in p31_lines)
          and not any('前8个月' in t or '后4个月' in t or '全部12个月' in t for t in p31_lines),
          'p31 补漏项/中数空格缺失')
    p32_sp = _spans(32)
    p32_bold = [sp['text'].strip() for sp in p32_sp if 'Bold' in sp['font']]
    check(p32_bold == ['毛利润', '净销售额', '利润率', '产品市场组合', '发货量'],
          'p32 加粗范围与英文版 5 处度量名不符: %s' % p32_bold)
    p32_bul = [sp for sp in p32_sp if sp['text'].strip() == '•']
    check(len(p32_bul) == 4 and all(abs(sp['origin'][0] - 61.6) < 0.15 for sp in p32_bul)
          and all(abs(sp['origin'][1] - y) < 0.06 for sp, y in zip(sorted(p32_bul, key=lambda s: s['origin'][1]), [366.32, 429.82, 493.32, 556.72])),
          'p32 示例项目符号数量/位置不符')
    p32_ex = [''.join(sp['text'] for sp in ln['spans']).strip()
              for bl in doc[31].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] if ln['spans'] and 360 < ln['spans'][0]['origin'][1] < 600]
    check(len(p32_ex) == 12 and any(t == '2026' for t in p32_ex) and any(t == '2025 和 2026' for t in p32_ex)
          and any(t == '2026-01..10' for t in p32_ex) and not any(t.endswith('202') or t == '6' for t in p32_ex),
          'p32 示例未恢复三行制或年份被拆: %s' % p32_ex)
    check(has(32, '副标题', 12.0, x=61.6, y=630.1)
          and not any('Bold' in sp['font'] for sp in p32_sp if sp['text'].strip() == '副标题')
          and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in p32_sp),
          'p32「副标题」仍加粗或正文越右缘 506.3')

    # R35 p33 整页 R19 重排（加粗收敛/项目符号/禁则/间距）+ p34 交叉引用与段距定点修
    p33_sp = _spans(33)
    p33_body = sorted(set(round(sp['origin'][1], 2) for sp in p33_sp if sp['color'] == 0x4b4d4f
                          and sp['text'].strip() != '•'))
    want33 = [106.90, 122.92, 144.72, 160.74, 176.76, 198.78, 214.80, 505.72, 521.74, 537.76,
              559.56, 575.58, 638.68, 654.70, 670.72]
    check(len(p33_body) == len(want33) and all(abs(a - b) < 0.06 for a, b in zip(p33_body, want33)),
          'p33 正文行基线未按 R19 重排: %s' % p33_body)
    p33_bold = [sp['text'].strip() for sp in p33_sp if 'Bold' in sp['font']]
    check(p33_bold == ['收入', '销量', '平均价格'], 'p33 加粗范围与英文版 3 处度量名不符: %s' % p33_bold)
    p33_bul = [sp for sp in p33_sp if sp['text'].strip() == '•']
    check(len(p33_bul) == 3 and all(abs(sp['origin'][0] - 89.9) < 0.15 for sp in p33_bul)
          and all(abs(sp['origin'][1] - y) < 0.06 for sp, y in zip(sorted(p33_bul, key=lambda s: s['origin'][1]),
                                                                    [144.72, 160.74, 176.76])),
          'p33 示例项目符号数量/位置不符')
    p33_lines = [''.join(sp['text'] for sp in ln['spans']).strip()
                 for bl in doc[32].get_text('dict')['blocks'] if bl['type'] == 0
                 for ln in bl['lines'] if ln['spans'] and 90 < ln['spans'][0]['origin'][1] < 785]
    check(any('见图 UN 2.2-2。' in t for t in p33_lines)
          and any('见图 UN 2.3。ISO 24896 规定了' in t for t in p33_lines)
          and not any(t.endswith('见') or t == 'UN 2.3。ISO 24896' for t in p33_lines),
          'p33 交叉引用或 ISO 24896 仍被拆行')
    check(not [t[:10] for t in p33_lines if t and t[0] in NO_START_CH]
          and not [t[-10:] for t in p33_lines if t and t[-1] in '（《「『“‘(']
          and all(sp['bbox'][2] <= 534.3 + ITALIC_PAD for sp in p33_sp),
          'p33 仍有行首禁则/行尾悬空开括号/越右缘')
    check(has(33, '屏幕页面上的标题', 12.0, x=89.9, y=485.3)
          and has(33, 'UN 2.3 统一图例和标签的位置', 13.0, x=89.9, y=618.3)
          and not [sp['text'].strip() for sp in p33_sp if 'Bold' in sp['font']
                   and sp['text'].strip() in ('屏幕页面上的标题', 'UN 2.3 统一图例和标签的位置')],
          'p33「屏幕页面上的标题」或 UN 2.3 标题仍加粗')
    p34_sp = _spans(34)
    p34_body = sorted(set(round(sp['origin'][1], 2) for sp in p34_sp if sp['color'] == 0x4b4d4f))
    want34 = [106.90, 310.82, 332.62, 354.42, 376.22, 398.02, 414.04, 621.99]
    check(len(p34_body) == len(want34) and all(abs(a - b) < 0.06 for a, b in zip(p34_body, want34)),
          'p34 正文行基线未按 R19 修正: %s' % p34_body)
    check(has(34, '图 UN 2.3：统一图例和标签的位置', 11.0, x=61.6, y=264.5)
          and has(34, '图例和类别标签', 12.0, x=61.6, y=293.4)
          and has(34, '图 UN 2.3-1：堆积柱形图的图例（示例）', 11.0, x=61.6, y=594.3)
          and not any('Bold' in sp['font'] for sp in p34_sp)
          and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in p34_sp),
          'p34 图题/小标题位置、字重或右缘异常')
    p34_lines = [''.join(sp['text'] for sp in ln['spans']).strip()
                 for bl in doc[33].get_text('dict')['blocks'] if bl['type'] == 0
                 for ln in bl['lines'] if ln['spans'] and 90 < ln['spans'][0]['origin'][1] < 785]
    check(any(t == '见图 UN 2.3-1。' for t in p34_lines)
          and any(t == '将堆积条形图的图例居中置于顶部条形上方，见图 UN 2.3-2。' for t in p34_lines)
          and not any('参见 图' in t or '参见图' in t for t in p34_lines),
          'p34 交叉引用仍未同行或仍有「参见 图」多余空格')

    # R36 p36–p40 对比英文版：删 p37 重复行 + 断行/禁则/间距/多余空格修复 + p40 整页 R19 重排
    def _sp(pn, lo=90, hi=790):
        return [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() and lo < sp['origin'][1] < hi and abs(sp['size'] - 12.0) < 0.05]
    def _lines(pn, lo=90, hi=790):
        return [''.join(sp['text'] for sp in ln['spans']).strip()
                for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] if ln['spans'] and lo < ln['spans'][0]['origin'][1] < hi]
    p36_ys = sorted(set(round(sp['origin'][1], 2) for sp in _sp(36) if sp['color'] == 0x4b4d4f))
    want36 = [106.90, 122.92, 138.94, 542.71, 564.50, 580.52, 602.33, 624.13, 645.93, 661.95, 677.97]
    check(len(p36_ys) == len(want36) and all(abs(a - b) < 0.06 for a, b in zip(p36_ys, want36)),
          'p36 正文行基线未按 R36 重排: %s' % p36_ys)
    p36_L = _lines(36)
    check(any('见图 UN 2.3-5。' in t for t in p36_L)
          and any('见图 UN 2.3-6 和图 UN 2.3-7。' in t for t in p36_L)
          and not any('另见 简化' in t or '参见 图' in t or '和 图 UN' in t for t in p36_L)
          and not [t for t in p36_L if t and t[0] in NO_START_CH]
          and has(36, '数据标签', 12.0, x=61.6, y=525.2)
          and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in _sp(36)),
          'p36 交叉引用/空格/禁则/右缘异常')
    p37_ys = sorted(set(round(sp['origin'][1], 2) for sp in _sp(37)))
    want37 = [452.82, 468.84, 484.86, 670.64, 686.66]
    check(len(p37_ys) == len(want37) and all(abs(a - b) < 0.06 for a, b in zip(p37_ys, want37)),
          'p37 正文行基线未按 R36 重排（含删重复首行）: %s' % p37_ys)
    p37_L = _lines(37)
    check(any(t == '也可放在堆积段外，见图 UN 2.3-8。' for t in p37_L)
          and any('见图 UN 2.3-9。' in t for t in p37_L)
          and not any('参见 图' in t or '见 图' in t for t in p37_L)
          and all(sp['bbox'][2] <= 534.3 + ITALIC_PAD for sp in _sp(37)),
          'p37 交叉引用/空格/右缘异常')
    p38_ys = sorted(set(round(sp['origin'][1], 2) for sp in _sp(38)))
    want38 = [371.07, 387.09, 408.90, 424.92, 440.94]
    check(len(p38_ys) == len(want38) and all(abs(a - b) < 0.06 for a, b in zip(p38_ys, want38)),
          'p38 正文行基线未按 R36 重排: %s' % p38_ys)
    p38_L = _lines(38)
    check(any('ISO 24896 将注释定义为' in t for t in p38_L)
          and any('SA 4.5“链接注释”' in t and t.endswith('见图 UN 2.4-1。') for t in p38_L)
          and not any('另见 阐明 规则' in t for t in p38_L)
          and not [t[:10] for t in p38_L if t and t[0] in NO_START_CH]
          and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in _sp(38)),
          'p38 ISO 24896/行首禁则/交叉引用/右缘异常')
    p39_ys = sorted(set(round(sp['origin'][1], 2) for sp in _sp(39)))
    want39 = [375.57, 391.59, 413.40]
    check(len(p39_ys) == len(want39) and all(abs(a - b) < 0.06 for a, b in zip(p39_ys, want39)),
          'p39 正文行基线未按 R36 重排: %s' % p39_ys)
    check(not any(t == '注。' for t in _lines(39)) and all(sp['bbox'][2] <= 534.3 + ITALIC_PAD for sp in _sp(39)),
          'p39 仍有寡行「注。」或越右缘')
    p40_ys = sorted(set(round(sp['origin'][1], 2) for sp in _sp(40) if sp['color'] == 0x4b4d4f))
    want40 = [129.05, 145.08, 161.10, 177.12, 198.91, 262.01, 278.03, 486.31, 502.32, 518.34,
              563.34, 579.36, 595.38, 611.40]
    check(len(p40_ys) == len(want40) and all(abs(a - b) < 0.06 for a, b in zip(p40_ys, want40)),
          'p40 正文行基线未按 R36 重排: %s' % p40_ys)
    p40_gaps = [round(b - a, 2) for a, b in zip(p40_ys, p40_ys[1:])
                if a not in (198.91, 278.03, 518.34)]
    check(all(any(abs(g - v) < 0.06 for v in (16.02, 17.5, 20.4, 21.8, 27.5, 42.7)) for g in p40_gaps),
          'p40 行距/段距不符 R19: %s' % [g for g in p40_gaps
                                       if not any(abs(g - v) < 0.06 for v in (16.02, 17.5, 20.4, 21.8, 27.5, 42.7))])
    p40_L = _lines(40)
    check(any('ISO 24896 规定了业务维度' in t for t in p40_L)
          and any('ISO 24896 要求对绝对度量和相对度量采用以下符号表示法：' in t for t in p40_L)
          and any('参见统一规则 UN 1.1' in t for t in p40_L)
          and not any('参见 统一 规则' in t or t == 'ISO' or t == '24896' for t in p40_L)
          and not [t[-6:] for t in p40_L if t and t[-1] in '（《「『“‘(']
          and not [t[:10] for t in p40_L if t and t[0] in NO_START_CH]
          and all(sp['bbox'][2] <= 506.35 + ITALIC_PAD for sp in _sp(40))
          and has(40, 'UN 3 统一维度', 14.0, x=61.6, y=108.7)
          and has(40, 'UN 3.1 统一度量', 13.0, x=61.6, y=241.6)
          and has(40, '绝对度量与相对度量', 12.0, x=61.6, y=545.9)
          and abs((262.01 - 198.91) - 63.10) < 0.06 and abs((563.34 - 518.34) - 45.00) < 0.06,
          'p40 断行/禁则/标题/右缘异常')

    # R37 p41–p50 对比英文版：编号/加粗体例 + ISO 24896 与代码不拆 + 禁则/间距/译文修复
    want37 = {
        41: [126.81, 142.83, 164.64, 180.66, 196.68, 212.70, 380.98, 557.40, 573.42,
             589.44, 611.25, 627.27, 649.07, 665.09],
        42: [106.90, 122.92, 296.20, 498.70, 514.72, 530.74, 546.76, 562.78, 578.81, 600.61,
             663.28, 679.30, 695.32],
        43: [106.90, 128.70, 150.49, 166.51, 188.31, 210.12, 226.14, 242.16, 269.73, 285.75,
             301.77, 317.79, 333.81, 355.60, 371.62, 393.43, 409.45, 425.47, 441.49],
        44: [285.11, 306.91, 322.93, 344.73, 360.75, 382.55, 398.57],
        45: [124.01, 145.45, 485.11, 501.13, 522.93],
        46: [374.07, 390.09, 406.11, 621.41, 637.43],
        47: [373.61, 389.63, 405.64, 620.30, 642.09, 658.11, 679.91, 695.93],
        48: [106.90, 122.92, 197.61, 213.63, 235.43, 251.45, 267.47, 592.48, 608.50, 624.52,
             646.31, 662.33, 678.35],
        49: [106.90, 122.92, 160.38, 393.45, 409.47, 503.78, 519.80, 535.82],
        50: [124.01, 140.03, 183.73, 199.75, 215.77, 255.81, 271.83, 293.80, 309.82,
             325.84, 363.20, 379.22, 395.24, 411.26, 448.59],
    }
    for pn, wy in want37.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线与 R98 不符: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not [t for t in ls if t.strip() in ('ISO', 'ISO 24896', '24896')]
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/ISO 孤行/右缘异常' % pn)
    check([x['text'].strip() for x in _sp(43) if 'Bold' in x['font']] == ['实际情景', '计划情景', '预测情景']
          and [x['text'].strip() for x in _sp(44) if 'Bold' in x['font']] == ['注：']
          and all('Bold' not in x['font'] for pn in range(41, 51) if pn not in (43, 44)
                  for x in _sp(pn)),
          'p41–p50 加粗范围与英文版不符')
    l41 = _lines(41)
    check(any('图 UN 3.1-1 所示。' in t for t in l41) and not any(t == '所示。' for t in l41)
          and any('类别宽度的 2/3。' in t for t in l41)
          and not any(t.endswith('占比（') or t == '2/3。' for t in l41)
          and has(41, '绝对度量', 12.0, x=89.9, y=106.4)
          and has(41, '相对度量（比率）', 12.0, x=89.9, y=539.9),
          'p41 断行/悬空开括号/标题异常')
    l42 = _lines(42)
    check(any('类别宽度的 1/3' in t for t in l42) and any('线宽为粗线的一半' in t for t in l42)
          and len([t for t in l42 if t.startswith('•') and t.endswith('？')]) == 4
          and has(42, '其他度量类型', 12.0, x=61.6, y=481.2)
          and has(42, 'UN 3.2 统一情景', 13.0, x=61.6, y=643.5),
          'p42 中数空格/标题位置异常')
    l43 = _lines(43)
    check(all(has(43, num, 12.0, x=89.9, y=y) and has(43, title, 12.0, x=107.9, y=y)
              for num, title, y in (('1', '实际情景', 150.49), ('2', '计划情景', 188.31),
                                    ('3', '预测情景', 210.12)))
          and any('ISO 24896 要求对情景类型采用一致的符号表示法' in t for t in l43)
          and any('有助于正确解读和比较。柱形、条形' in t for t in l43),
          'p43 编号体例/加粗/ISO 24896/行首句号未修')
    l44 = _lines(44)
    check(has(44, '图 UN 3.2-1：实测数据的视觉呈现（示例）', 11.0, x=61.6, y=679.2)
          and any('或“上年同月”比较' in t for t in l44)
          and any(t.startswith('注：如果在时间序列中') for t in l44),
          'p44 图题译文/顿号/注：加粗异常')
    l45 = _lines(45)
    check(any('如用“PL”表示计划，用“BU”表示预算。' in t for t in l45)
          and has(45, '计划情景：计划数据', 12.0, x=89.9, y=106.5)
          and has(45, '预测情景：预期数据', 12.0, x=89.9, y=467.6)
          and has(45, '图 UN 3.2-2：计划数据的视觉呈现（示例）', 11.0, x=89.9, y=426.7),
          'p45 BU 拆行或标题/图题异常')
    l46 = _lines(46)
    check(any('ISO 24896 要求统一时间的表示方式' in t for t in l46)
          and any('时间在图表中的排列方向，以及如何在水平时间轴上区分不同类型的时间段' in t for t in l46)
          and any('ISO 24896 采纳了使用水平坐标轴' in t for t in l46)
          and has(46, 'UN 3.3 统一时间段，使用水平坐标轴', 13.0, x=61.6, y=353.7)
          and has(46, '时间段的视觉方向', 12.0, x=61.6, y=603.9),
          'p46 ISO 24896 拆行或标题异常')
    l47 = _lines(47)
    check(any('YYYY-MM-DD 格式，如 2026-06-29' in t for t in l47)
          and any('“.2026”' in t for t in l47) and any('“2026.”' in t for t in l47)
          and any('“Jun.”' in t for t in l47),
          'p47 日期模式/引号代码拆行')
    l48 = _lines(48)
    check(any('ISO 24896 用不同的类别宽度区分不同类型的时间段' in t for t in l48)
          and any('见图 UN 3.3-3。' in t for t in l48)
          and any('ISO 24896 要求对结构维度采用一致的符号表示法' in t for t in l48)
          and not any('见 图' in t for t in l48)
          and has(48, '类别宽度', 12.0, x=61.6, y=180.1)
          and has(48, 'UN 3.4 统一结构维度，使用垂直坐标轴', 13.0, x=61.6, y=572.1),
          'p48 ISO 24896/空格/标题异常')
    l49 = _lines(49)
    check(any('ISO 24896 定义了情景分析、时间序列分析和结构分析' in t for t in l49)
          and any('本章另设 UN 4.4，介绍调整分析。' in t for t in l49)
          and any('ISO 24896 情景分析的符号表示法标准' in t for t in l49)
          and has(49, 'UN 4 统一分析', 14.0, x=89.9, y=373.1)
          and has(49, 'UN 4.1 统一情景分析', 13.0, x=89.9, y=483.4),
          'p49 ISO 24896 拆行或标题异常')
    l50 = _lines(50)
    check(any('PL 2027。' in t for t in l50) and any(t == '最后列 AC 2026。' for t in l50)
          and any('2026 和 2025）。' in t for t in l50)
          and any('PY 用浅色实心填充，见图 UN 4.1-1 和图 UN 4.1-2。' in t for t in l50)
          and has(50, '情景比较', 12.0, x=61.6, y=106.5)
          and has(50, '图 UN 4.1-1：带情景比较的柱形图（示例）', 11.0, x=61.6, y=694.8),
          'p50 代码/交叉引用拆行或标题异常')

    # R38 p51–p60 对比英文版：R19 间距重排 + 补 11 处项目符号与加粗 + Ø 符号/译文修复 + 代码与交叉引用不拆
    want38 = {
        51: [372.11, 393.91, 409.93, 425.95, 447.75, 469.55, 485.57, 507.36, 545.19, 561.21,
             583.01, 599.03, 620.82, 636.84],
        52: [106.90, 122.92, 138.94, 154.96, 192.79, 435.50, 457.30, 473.32, 495.12, 511.14,
             527.16],
        53: [310.00, 326.02, 342.04, 363.84, 379.86, 417.68, 433.70, 493.71, 515.51, 531.53,
             553.32, 575.12, 591.15, 607.17, 623.19],
        54: [106.9, 122.92, 144.73, 160.75, 176.77, 192.79, 214.58, 236.38, 252.4, 274.2, 290.22, 312.02, 582.6, 598.62, 614.64, 652.45, 668.47],
        55: [308.22, 324.23, 346.03, 362.05, 399.87, 415.89, 476.78, 492.80],
        56: [124.01, 140.03, 161.84, 177.86, 193.88, 487.70, 515.20, 531.22, 547.24, 569.04,
             612.55, 628.58, 644.60, 666.40, 682.42],
        57: [105.07, 121.09, 142.89, 158.92, 241.41, 263.22, 356.91, 378.72, 394.73, 676.09, 692.12],
        58: [106.90, 122.92, 197.61, 213.63, 235.43, 251.45, 488.68, 504.70, 526.50, 600.70,
             616.72, 632.74, 654.55, 670.57, 686.59],
        59: [271.61, 287.63, 309.43, 387.21, 403.23, 419.25, 441.05, 518.71, 534.73, 556.52,
             572.54],
        60: [271.61, 287.63, 303.64, 325.45, 341.47],
    }
    for pn, wy in want38.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线与 R99 不符: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not [t for t in ls if t.strip() in ('ISO', 'ISO 24896', '24896')]
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/ISO 孤行/右缘异常' % pn)
    bul38 = {51: 4, 53: 2, 54: 2, 56: 2, 57: 1}
    for pn, n in bul38.items():
        dots = [x for x in _sp(pn) if x['text'].strip() == '•']
        check(len(dots) == n and all(abs(x['bbox'][0] - (89.9 if pn % 2 else 61.6)) < 0.1 for x in dots),
              'p%d 项目符号数量/位置异常（应 %d 个）' % (pn, n))
    bold38 = {51: ['计划偏差：', '上年偏差：', '计划偏差：', '上年偏差：'],
              52: ['注：'],
              53: ['计划偏差：', '上年偏差：'],
              54: ['计划偏差：', '上年偏差：']}
    for pn, wb_ in bold38.items():
        check([x['text'].strip() for x in _sp(pn) if 'Bold' in x['font']] == wb_,
              'p%d 加粗范围与英文版不符' % pn)
    check(all('Bold' not in x['font'] for pn in range(55, 61) for x in _sp(pn)),
          'p55–p60 出现多余加粗')
    l51 = _lines(51)
    check(any('（AC-PL）' in t for t in l51) and any('（FC-PL）' in t for t in l51)
          and any('（另见 ISO 24896）。' in t for t in l51)
          and has(51, '绝对偏差', 12.0, x=89.9, y=354.6),
          'p51 引号代码/交叉引用拆行或标题异常')
    l52 = _lines(52)
    check(any('见图 UN 4.1-3。' in t for t in l52) and any('见图 UN 4.1-4。' in t for t in l52)
          and any('另见表达规则 EX 2.5' in t for t in l52)
          and any('被减数是 PL' in t for t in l52) and not any('业务事项' in t for t in l52),
          'p52 交叉引用/另见/业务议题异常')
    l53 = _lines(53)
    check(any('以 PL 或 BU 为参考时' in t for t in l53)
          and any('以 PY 为参考时，坐标轴采用浅色实心填充' in t for t in l53)
          and any('AC 50% - PL 40% = +10pp（增加 10 个百分点）。' in t for t in l53)
          and any('(FC-PL)/PL*100' in t for t in l53)
          and any('（当将 FC 与 PL 比较时）' in t for t in l53)
          and has(53, '相对偏差', 12.0, x=89.9, y=476.2),
          'p53 代码/交叉引用拆行或标题异常')
    l54 = _lines(54)
    check(any(t == '利润 AC = 30' for t in l54) and any(t == '利润 PL = -30' for t in l54)
          and any(t == 'ΔPL = +60' for t in l54)
          and any(t == 'ΔPL% = 60 / (-30) = -200% → 显示 N/A' for t in l54)
          and '见图 UN 4.1-5 和图 UN 4.1-6。' in ''.join(l54)
          and '“销售额增长率（%）”' in ''.join(l54)
          and not any('业务事项' in t for t in l54)
          and has(54, '图 UN 4.1-5：带相对偏差的柱形图（示例）', 11.0, x=61.6, y=553.3),
          'p54 四行公式/交叉引用/术语/图题异常')
    l55 = _lines(55)
    check(any('ISO 24896 要求' in t for t in l55)
          and has(55, 'UN 4.2 统一时间序列分析', 13.0, x=89.9, y=456.4)
          and has(55, '图 UN 4.2：统一时间序列分析', 11.0, x=89.9, y=649.7),
          'p55 ISO 24896 拆行或标题异常')
    l56 = _lines(56)
    check(any('YTD 时间跨度' in t for t in l56) and any('“_Jun 2026”' in t for t in l56)
          and any('“January_June 2026”' in t for t in l56)
          and any('“_Jun 2026Ø”' in t for t in l56)
          and has(56, '图 UN 4.2-1：柱形图中的年初至今标签（示例）', 11.0, x=61.6, y=458.5),
          'p56 代码/Ø 符号/图题异常')
    l57 = _lines(57)
    check(any('“_Jun 2026.”。' in t for t in l57) and any('“Jun 2026_”。' in t for t in l57)
          and any('“~Jun 2026”或“~JunØ”' in t for t in l57)
          and any('见图 UN 4.2-2。' in t for t in l57)
          and any('滚动年度总计 MAT' in t for t in l57)
          and has(57, '图 UN 4.2-2：柱形图中的滚动分析标签（示例）', 11.0, x=89.9, y=646.8),
          'p57 代码/Ø 符号/交叉引用拆行')
    l58 = _lines(58)
    check(any('“100%”或“100”' in t for t in l58)
          and any('ISO 24896 定义了' in t for t in l58)
          and any('添加“Ø”符号' in t or '“Ø”符号' in t for t in l58)
          and any('“EuropeØ”或“Ø464”，见图 UN 4.3-1。' in t for t in l58)
          and has(58, 'UN 4.3 统一结构分析', 13.0, x=61.6, y=468.3)
          and not any('统一 结构分析' in t for t in l58),
          'p58 Ø 符号/节标题空格/引用异常')
    l59 = _lines(59)
    check(any('“country names↓”或“product sales↑”。' in t for t in l59)
          and any('设为 1 或 100%' in t for t in l59)
          and any('ISO 24896 的未来版本' in t for t in l59)
          and any('见图 UN 4.3-2。' in t for t in l59),
          'p59 引号代码/ISO 24896/交叉引用拆行')
    l60 = _lines(60)
    check(any('见图 UN 4.3-3。' in t for t in l60)
          and has(60, '图 UN 4.3-3：结构化归一化的视觉呈现（示例）', 11.0, x=61.6, y=711.1),
          'p60 交叉引用/图题异常')

    # R40 p61–p70 对比英文版：R19 间距重排 + 补 4 处项目符号与加粗 + p70 底图删除英文残留「ES」+ 交叉引用/代码/术语修复
    want39 = {
        61: [127.89, 143.91, 159.93, 181.72, 203.52, 296.40, 312.42, 388.59, 404.61, 420.64, 671.10, 687.12],
        62: [344.22, 360.23, 422.40, 438.42, 460.22, 482.02, 498.04, 514.05],
        63: [374.88, 396.68, 412.70, 428.72, 450.52, 466.54],
        64: [376.31, 392.33, 419.82, 435.84, 451.86],
        65: [126.90, 148.70, 164.72, 180.74, 202.55, 218.57, 234.59, 553.10, 569.12],
        66: [376.59, 468.70, 484.72, 500.74, 522.54],
        67: [126.90, 142.92, 158.94, 362.60, 378.62, 394.64, 410.66, 432.46, 448.48, 464.50],
        68: [142.15, 163.96, 179.98, 201.77, 284.20, 360.40, 376.42, 392.44, 579.00, 595.02],
        69: [127.41, 143.43, 352.00, 368.02, 384.04, 400.06, 475.90, 491.92],
        70: [129.05, 207.11, 223.13, 440.40, 478.22, 494.24],
    }
    for pn, wy in want39.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线与 R100 不符: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not [t for t in ls if t.strip() in ('ISO', 'ISO 24896', '24896')]
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/ISO 孤行/右缘异常' % pn)
    bul39 = {64: 2, 65: 2}
    for pn, n in bul39.items():
        dots = [x for x in _sp(pn) if x['text'].strip() == '•']
        check(len(dots) == n and all(abs(x['bbox'][0] - (89.9 if pn % 2 else 61.6)) < 0.1 for x in dots),
              'p%d 项目符号数量/位置异常（应 %d 个）' % (pn, n))
    bold39 = {64: ['突出关键信息：', '突出附加数值：'],
              65: ['指数：', '基准：'],
              68: ['校验'],
              78: ['阐明'],
              87: ['结构化']}
    for pn, wb_ in bold39.items():
        check([x['text'].strip() for x in _sp(pn) if 'Bold' in x['font'] and x['text'].strip()] == wb_,
              'p%d 加粗范围与英文版不符' % pn)
    check(all('Bold' not in x['font'] for pn in range(61, 64) for x in _sp(pn))
          and all('Bold' not in x['font'] for pn in range(66, 68) for x in _sp(pn))
          and all('Bold' not in x['font'] for pn in range(69, 71) for x in _sp(pn)),
          'p61–p70 出现多余加粗')
    check(has(61, 'UN 4.4 统一调整分析', 13.0, x=89.9, y=107.5)
          and has(66, 'UN 5.2 统一刻度标记', 13.0, x=61.6, y=449.0)
          and has(68, '校验——确保视觉完整性', 14.0, x=61.6, y=121.8)
          and has(70, '图 CH 2.2：用创意图形呈现量级悬殊的数值', 11.0, x=61.6, y=651.6),
          'p61/p66 标题空格、p68 章标题或 p70 图题异常')
    l61 = _lines(61)
    check(any('见图 UN 5.1-1。' in t for t in l61)
          and any('ISO 24896 定义了' in t for t in l61)
          and any('ISO 24896 要求组织统一这类标记的设计' in t for t in l61),
          'p61 交叉引用/ISO 24896 拆行')
    l63 = _lines(63)
    check(any('见图 UN 5.1-3。' in t for t in l63) and any('CAGR：10.8%' in t for t in l63),
          'p63 交叉引用拆行')
    l64 = _lines(64)
    check(any('见图 UN 5.1-4。' in t for t in l64),
          'p64 交叉引用拆行')
    l65 = _lines(65)
    check(any('见图 UN 5.1-5。' in t for t in l65) and any('“Market avg.”' in t for t in l65)
          and any('见图 UN 5.1-6。' in t for t in l65)
          and not any('参见 图 UN' in t for t in l65),
          'p65 交叉引用/代码拆行')
    l66 = _lines(66)
    check(any('ISO 24896 要求在使用不同刻度' in t for t in l66)
          and any('见图 UN 5.2。' in t for t in l66)
          and not any('参见 图 UN' in t for t in l66),
          'p66 ISO 24896/交叉引用拆行')
    l67 = _lines(67)
    check(any('见图 UN 5.2-3。' in t for t in l67) and any('见图 UN 5.3。' in t for t in l67)
          and any('ISO 24896 允许' in t for t in l67)
          and not any('参见 图 UN' in t for t in l67),
          'p67 ISO 24896/交叉引用拆行')
    l68 = _lines(68)
    check(any('按照 ISO 24896 的要求' in t for t in l68),
          'p68 ISO 24896 拆行')
    l69 = _lines(69)
    check(any('见图 CH 1.2。' in t for t in l69) and any('见图 CH 1.3。' in t for t in l69)
          and '相同的组距。例如，每个年龄组均跨10年。' in ''.join(l69).replace(' ', ''),
          'p69 交叉引用拆行或译文未修')
    l70 = _lines(70)
    check(any('按照 ISO 24896 的要求，应避免这种做法，见图 CH 2.1。' in t for t in l70)
          and any('见图 CH 2.2。' in t for t in l70)
          and any('CH 3“避免误导性表示”' in t for t in l70),
          'p70 交叉引用/ISO 24896/CH 3 拆行')

    # R41 p71–p80 对比英文版：R19 间距重排 + p77 补译括注 + 禁则/交叉引用/ISO 24896 拆行修复
    want41 = {
        71: [127.89, 207.11, 223.13, 239.14, 472.1, 488.12],
        72: [127.41, 143.43, 159.45, 175.47, 191.48, 207.5, 425.5, 441.52, 517.7,
             533.72, 549.74],
        73: [127.41, 143.43, 360.7, 376.72, 579.01, 595.03, 655.59, 671.61, 687.63],
        74: [255.72, 271.73, 332.3, 348.32, 425.6, 441.62, 502.1],
        75: [127.41],
        76: [],
        77: [157.21, 179.0, 195.02, 216.82, 232.84],
        78: [146.09, 167.88, 183.9, 205.70, 316.81, 393.09, 409.11, 425.14,
             642.29, 658.31],
        79: [106.62, 122.64, 325.41, 341.43, 402.0, 418.02, 434.04, 667.0, 683.02],
        80: [286.61, 302.63, 521.3, 537.32, 613.39, 629.41, 645.43, 667.23, 683.25],
    }
    caps41 = {
        71: [(412.31, '图 CH 3.1：使用正确的面积比较，优先采用线性比较'),
             (661.51, '图 CH 3.2：使用正确的体积比较，优先采用线性比较')],
        72: [(364.41, '图 CH 3.3：避免在地图中使用误导性的着色区域'),
             (707.11, '图 CH 4.1：对同一单位使用相同刻度')],
        73: [(300.91, '图 CH 4.2：使图表尺寸与数据相匹配'),
             (550.01, '图 CH 4.3：必要时使用刻度标记')],
        74: [(226.71, '图 CH 4.4：必要时使用离群值标记'), (659.71, '图 CH 5.1：展示通胀的影响')],
        75: [(298.91, '图 CH 5.2：展示汇率影响')],
        78: [(582.5, '图 SA 1.1：了解自身目标')],
        79: [(264.52, '图 SA 1.2：了解目标受众'), (607.21, '图 SA 2.1：梳理情况')],
        80: [(226.71, '图 SA 2.2：解释问题'), (460.01, '图 SA 2.3：提出问题')],
    }
    for pn, cs in caps41.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y),
                  'p%d 图题 %s 异常' % (pn, c[:12]))
    for pn, wy in want41.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R41 重排: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not any('Bold' in x['font'] and not (pn == 78 and x['text'].strip() == '阐明')
                          for x in sp)
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/多余加粗/右缘异常' % pn)
    l71 = _lines(71)
    check(any('见图 CH 3.1。' in t for t in l71) and any('面积表示数值' in t for t in l71),
          'p71 交叉引用或开括号拆行')
    l72 = _lines(72)
    check(any('EX 2.1“替换饼图和环形图”的例外' in t for t in l72)
          and any('见图 CH 3.3）。' in t for t in l72)
          and any('或者——如果无法做到——' in t for t in l72)
          and any('ISO 24896 的要求' in t for t in l72)
          and any('见图 CH 4.1。' in t for t in l72)
          and any('（见 CH 4.3 和 UN 5.2）' in t for t in l72),
          'p72 EX 2.1/ISO 24896/交叉引用/破折号/括号拆行')
    l73 = _lines(73)
    check(any('10 的幂' in t for t in l73) and any('见图 CH 4.3。' in t for t in l73)
          and any('SUCCESS 规则 UN 5.2“统一刻度标记”。' in t for t in l73),
          'p73 10 的幂/交叉引用/规则编号拆行')
    l74 = _lines(74)
    check(any('SUCCESS 规则 UN 5.3“统一离群值标记”。' in t for t in l74)
          and any('对于较长的时间序列，汇率和通胀效应可能使视觉印象产生偏差，' in t for t in l74),
          'p74 规则编号/词内拆行')
    l77 = _lines(77)
    check(any('表达（选择恰当的视觉呈现）和凝练（提高信息密度）介绍视觉构图原则：' in t for t in l77)
          and not any(t.strip() == '表达和' for t in l77)
          and abs((179.0 - 157.21) - 21.8) < 0.06 and abs((216.82 - 195.02) - 21.8) < 0.06,
          'p77 补译括注或段距异常')
    l80 = _lines(80)
    check(any('陈述发现、解释原因或提出建议' in t for t in l80) and any('只陈述一个可核实的发现' in t for t in l80),
          'p80 词组拆行')
    check(has(77, '构图', 19.0, x=89.9, y=121.7)
          and has(78, '阐明——传达信息', 14.0, x=61.6, y=122.6),
          'p77/p78 章节标题异常')
    # p70 底图 p070.svg 彻底删除英文标题残留「ES」（非遮盖），渲染该区域须为空白
    pix39 = doc[69].get_pixmap(dpi=144, clip=pymupdf.Rect(430, 408, 446, 423))
    _nw39 = sum(1 for i in range(0, len(pix39.samples), pix39.n)
                if min(pix39.samples[i], pix39.samples[i + 1], pix39.samples[i + 2]) < 235)
    check(_nw39 == 0, 'p70 CH 2.2 标题右侧仍有非白像素（疑似残留「ES」）: %d' % _nw39)
    svg70 = open(os.path.join(HERE, 'assets', 'p070.svg'), encoding='utf-8').read()
    check('<g clip-path="url(#clip_171)">' not in svg70 and 'mask="url(#mask_172)"' not in svg70,
          'p070.svg 仍含英文标题残留字形块（R41 应彻底删除）')

    # R43 p81–p90 对比英文版：R19 间距重排 + 译名/图题统一 + 5 处项目符号 + 禁则/编号拆行修复
    want43 = {
        81: [106.62, 122.64, 293.8],
        82: [127.41, 143.43, 159.45, 343.13, 359.14, 380.94, 396.96, 477.4, 553.59, 569.61, 585.63],
        83: [286.61, 302.63, 318.64, 505.2, 521.22, 597.29, 613.31, 629.33, 645.35],
        84: [255.72, 271.73, 332.02, 348.04, 549.7, 565.72, 587.52, 603.54],
        85: [260.0, 276.02, 292.04, 353.6, 430.0, 446.02, 462.04, 478.06, 494.07],
        86: [127.41, 143.43],
        87: [147.52, 163.54, 185.33, 201.35, 279.11, 295.13, 311.14, 387.09, 403.11, 419.14, 652.1, 668.12],
        88: [286.61, 302.63, 318.64, 551.5, 567.52],
        89: [256.0, 272.02, 349.61, 365.63, 441.41, 463.21, 485.0, 501.02, 517.04, 538.85, 554.87],
        90: [286.61, 302.63, 324.42, 346.22, 362.24, 384.04, 585.49, 607.3],
    }
    caps43 = {
        81: [(264.52, '图 SA 3.1：陈述发现、解释原因或提出建议'),
             (686.89, '图 SA 3.1-1：信息分类（来源：Hichert, R. 与 Kornwachs, K.）')],
        82: [(316.71, '图 SA 3.2：先阐明信息')],
        83: [(226.71, '图 SA 4.1：提供证据'), (475.91, '图 SA 4.2：使用精准措辞')],
        84: [(226.71, '图 SA 4.3：突出信息'), (489.9, '图 SA 4.4：注明来源')],
        85: [(230.81, '图 SA 4.5：链接注释'), (682.8, '图 SA 5.1：重复信息')],
        86: [(300.91, '图 SA 5.2：解释后果')],
        87: [(592.41, '图 ST 1.1：使用一致的项目')],
        88: [(226.71, '图 ST 1.2：使用一致的陈述类型'), (491.81, '图 ST 1.3：使用一致的措辞')],
        89: [(226.71, '图 ST 1.4：使用一致的视觉元素')],
        90: [(226.71, '图 ST 2.1：构建互不重叠的报告结构'), (525.7, '图 ST 2.2：构建互不重叠的业务度量')],
    }
    for pn, cs in caps43.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y),
                  'p%d 图题 %s 异常' % (pn, c[:12]))
    for pn, wy in want43.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R43 重排: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not any('Bold' in x['font'] and not (pn == 87 and x['text'].strip() == '结构化')
                          for x in sp)
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/多余加粗/右缘异常' % pn)
    for pn, ndot, dx in [(89, 3, 107.9), (90, 2, 79.6)]:
        dots = [x for x in _sp(pn) if x['text'].strip() == '•']
        items = [x for x in _sp(pn) if abs(x['origin'][0] - dx) < 0.1 and abs(x['size'] - 12.0) < 0.05]
        check(len(dots) == ndot and len(items) >= ndot
              and all(abs(abs(d['bbox'][0] - dx) - 18.0) < 0.1 for d in dots),
              'p%d 项目符号 %d 处或 18pt 缩进异常' % (pn, ndot))
    l83 = _lines(83)
    check(any('UN 1.1“统一术语和缩写”和 UN 1.2“统一数字、单位与日期”' in t for t in l83)
          and any('仅用“相关”或“显著”' in t for t in l83), 'p83 规则编号/引号拆行')
    l84 = _lines(84)
    check(any('UN 5.1“统一突出显示标记”' in t for t in l84)
          and not any('统一突出标记”' in t for t in l84)
          and any('但书面报告、讲义和仪表板必须包含来源。' in t for t in l84),
          'p84 UN 5.1 译名或行首顿号异常')
    l85 = _lines(85)
    check(any('UN 2.4“统一注释”' in t for t in l85)
          and any('UN 5.1“统一突出显示标记”' in t for t in l85)
          and any('更轻松、更快地理解注释。' in t for t in l85), 'p85 规则编号或「快速」词内断行')
    l87 = _lines(87)
    check(any('或者——如图 ST 1.1 右侧所示——' in t for t in l87)
          and any('图 ST 1.2 的右侧' in t for t in l87)
          and not any(t.strip() == '。' for t in l87), 'p87 破折号/交叉引用/句号孤行')
    l88 = _lines(88)
    check(any('图 ST 1.3 右侧的四条建议都以动词开头' in t for t in l88)
          and any('视觉元素——尤其是在列表排列中——' in t for t in l88), 'p88 编号/词内断行')
    l89 = _lines(89)
    check(any('UN 3.4“统一结构维度，使用垂直坐标轴”' in t for t in l89)
          and any('图 ST 2.1 左侧的项目说明中' in t for t in l89), 'p89 规则编号拆行')
    l90 = _lines(90)
    check(any('ST 2.2 构建互不重叠的业务度量' in t for t in _lines(90))
          and any('ST 2.3 构建互不重叠的结构维度' in t for t in l90)
          and not any('构建不重叠的' in t for t in l90), 'p90 ST 2.2/2.3 标题译名未统一')
    check(has(91, '图 ST 2.3：构建互不重叠的结构维度', 11.0, x=89.9, y=228.32),
          'p91 图 ST 2.3 图题未与 p90 ST 2.3 标题联动统一')
    check(has(87, '结构化——组织内容', 14.0, x=89.9, y=122.66)
          and any(x['color'] == 0xff6600 and x['text'].strip() == '结构化——组织内容' for x in doc[86].get_text("dict")["blocks"] if x["type"]==0 for ln in x["lines"] for x in ln["spans"]),
          'p87 章标题异常')

    # R22 p11–p13 目录页重建：无底图残留；统一 #4c4d4f（标题橙）；字重按英文版（仅分组标题/一级条目粗体）；
    # 代码列 / 说明列对齐；页码逐条与英文版一致
    TOC_CODE = re.compile(r'^(SI|UN|CH|SA|ST|EX|CO) \d+(?:\.\d+)?$')
    TOC_MERGED = re.compile(r'^((?:SI|UN|CH|SA|ST|EX|CO) \d+(?:\.\d+)?) (\S.*)$')
    TOC_LAYOUT = {11: ((89.9, 328.8), (125.7, 364.5)),
                  12: ((61.6, 300.4), (97.4, 336.2)),
                  13: ((89.9, 328.8), (125.7, 364.5))}
    EN_TOC_LAYOUT = {11: ((90.7, 329.6), (124.7, 363.5)),
                     12: ((62.4, 301.2), (96.4, 335.2)),
                     13: ((90.7, 329.6), (124.7, 363.5))}
    FR_TOC = pymupdf.Font(fontfile=os.path.join(HERE, 'fonts', 'SarasaGothicSC-Regular.ttf'))
    FB_TOC = pymupdf.Font(fontfile=os.path.join(HERE, 'fonts', 'SarasaGothicSC-Bold.ttf'))

    def _toc_rows(document, pn, layout):
        (cx0, cx1), (dx0, dx1) = layout
        raw = [sp for bl in document[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans']
               if sp['text'].strip() and sp['origin'][1] < 785]
        raw.sort(key=lambda sp: (0 if sp['origin'][0] < 295 else 1, sp['origin'][1], sp['bbox'][0]))
        clusters = []
        for sp in raw:
            col = 0 if sp['origin'][0] < 295 else 1
            y = sp['origin'][1]
            if clusters and clusters[-1][0] == col and abs(y - clusters[-1][1]) < 0.7:
                clusters[-1][2].append(sp)
            else:
                clusters.append([col, y, [sp]])
        entries, cur = [], None
        for col, y, sps in clusters:
            sps = sorted(sps, key=lambda s: s['bbox'][0])
            minx = sps[0]['bbox'][0]
            dx = dx0 if col == 0 else dx1
            head = [s for s in sps if s['bbox'][0] - minx < 30.0]
            code = ' '.join(''.join(s['text'] for s in head).split())
            whole = ''.join(s['text'] for s in sps).strip()
            mm = TOC_MERGED.match(whole) if len(sps) == 1 else None
            if TOC_CODE.match(code):
                rest = [s for s in sps if s['bbox'][0] - minx >= 30.0]
                cur = dict(col=col, y=y, code=code, bold='Bold' in head[0]['font'], code_x=minx,
                           desc_x=rest[0]['bbox'][0] if rest else None,
                           bold_desc='Bold' in rest[0]['font'] if rest else None, merged=False,
                           x1=sps[-1]['bbox'][2],
                           lines=[''.join(s['text'] for s in rest).strip()] if rest else [], last_y=y)
                entries.append(cur)
            elif mm:
                # 代码与说明间距 < PyMuPDF 合并阈值时，同一 span 内同时含代码与说明
                cur = dict(col=col, y=y, code=mm.group(1), bold='Bold' in sps[0]['font'], code_x=minx,
                           desc_x=dx, bold_desc='Bold' in sps[0]['font'], merged=True,
                           x1=sps[0]['bbox'][2], lines=[mm.group(2).strip()], last_y=y)
                entries.append(cur)
            elif (cur is not None and col == cur['col'] and cur['desc_x'] is not None
                  and abs(sps[0]['bbox'][0] - cur['desc_x']) < 0.6 and 0 < y - cur['last_y'] < 30):
                cur['lines'].append(''.join(s['text'] for s in sps).strip())
                cur['last_y'] = y
        out = []
        for e in entries:
            m = re.search(r'(\d+)\s*$', e['lines'][-1]) if e['lines'] else None
            out.append((e['col'], e['code'], int(m.group(1)) if m else None, e))
        return out

    en_path2 = os.path.join(HERE, '..', 'IBCS_Standards_2.0.pdf')
    en_toc_doc = pymupdf.open(en_path2) if os.path.isfile(en_path2) else None
    for pn in (11, 12, 13):
        rows = _toc_rows(doc, pn, TOC_LAYOUT[pn])
        (cx0, cx1), (dx0, dx1) = TOC_LAYOUT[pn]
        check(len(doc[pn - 1].get_images()) == 0,
              'p%d 目录页仍有底图残留（应为纯文字：无 SVG/位图）' % pn)
        check(len(rows) > 0 and all(r[2] is not None for r in rows), 'p%d 目录有条目缺页码' % pn)
        body = [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans'] if sp['text'].strip() and sp['origin'][1] < 785]
        cols = {}
        for sp in body:
            k = '%06x' % sp['color']
            cols[k] = cols.get(k, 0) + 1
        if pn == 11:
            check(cols == {'4c4d4f': len(body) - 1, 'ff6600': 1},
                  'p11 目录色调应为标题橙 + 其余 #4c4d4f: %s' % cols)
            title = [sp for sp in body if sp['text'].strip() == '目录' and sp['origin'][1] < 140]
            check(len(title) == 1 and abs(title[0]['origin'][1] - 121.5) < 0.1
                  and abs(title[0]['size'] - 14.0) < 0.05 and abs(title[0]['bbox'][0] - 89.9) < 0.05,
                  'p11 标题「目录」位置/字号异常（应 89.9/121.5/14pt）')
            rr = [sp for sp in body if sp['text'].strip() == '®']
            ib = [sp for sp in body if sp['text'].strip() == 'IBCS' and sp['origin'][1] < 200]
            check(len(rr) == 1 and abs(rr[0]['size'] - 6.0) < 0.05 and len(ib) == 1
                  and abs(rr[0]['origin'][1] + 3.5 - ib[0]['origin'][1]) < 0.15
                  and rr[0]['bbox'][0] >= ib[0]['bbox'][2] - 0.2,
                  'p11 IBCS® 的 ® 应为 6pt 上标紧跟 IBCS')
        else:
            check(set(cols) == {'4c4d4f'}, 'p%d 目录页文字应全部 #4c4d4f: %s' % (pn, cols))
        for sp in body:
            t = sp['text'].strip()
            if abs(sp['size'] - 11.0) < 0.03:
                check('Bold' in sp['font'] and sp['color'] == 0x4c4d4f,
                      'p%d 分组标题应 11pt 粗体 #4c4d4f（且不得拆成两段）: %r' % (pn, t[:14]))
            if abs(sp['size'] - 13.0) < 0.03:
                check('Bold' not in sp['font'] and sp['color'] == 0x4c4d4f,
                      'p%d 章行应 13pt 常规 #4c4d4f: %r' % (pn, t[:14]))
            check(t not in ('–', '-'), 'p%d 存在被拆出的单独破折号 span' % pn)
        for col, code, page, e in rows:
            wb = '.' not in code
            check(e['bold'] == wb and e['bold_desc'] == wb,
                  'p%d %s 字重错误（一级条目粗体、子条目常规）' % (pn, code))
            check(abs(e['code_x'] - (cx0 if col == 0 else cx1)) < 0.05,
                  'p%d %s 代码列 x=%.2f 未对齐' % (pn, code, e['code_x']))
            want_dx = dx0 if col == 0 else dx1
            if e['merged']:
                f = FB_TOC if wb else FR_TOC
                exp_x1 = want_dx + f.text_length(e['lines'][0], 10.0)
                check(abs(e['x1'] - exp_x1) < 0.4,
                      'p%d %s 说明列右缘 %.2f 与对齐列不符（应 %.2f）' % (pn, code, e['x1'], exp_x1))
            else:
                check(abs(e['desc_x'] - want_dx) < 0.05,
                      'p%d %s 说明列 x=%.2f 未对齐' % (pn, code, e['desc_x']))
        if en_toc_doc is not None:
            en_rows = _toc_rows(en_toc_doc, pn, EN_TOC_LAYOUT[pn])
            got = [(r[0], r[1], r[2]) for r in rows]
            want = [(r[0], r[1], r[2]) for r in en_rows]
            diff = [(a, b) for a, b in zip(got, want) if a != b]
            check(got == want, 'p%d 目录条目/页码与英文版不一致（%d/%d 条）: %s'
                  % (pn, len(got), len(want), diff[:5]))
            for (c1, cd1, p1, e1), (c2, cd2, p2, e2) in zip(rows, en_rows):
                check(len(e1['lines']) <= len(e2['lines']),
                      'p%d %s 折行数=%d 多于英文版 %d' % (pn, cd1, len(e1['lines']), len(e2['lines'])))

    # R39 p151–p156 对比英文版：R19 间距重排 + 重复「图」/禁则/编号拆行/译文统一修复
    want39_my = {
        151: [127.89, 143.91, 330.11, 346.13, 367.93, 389.73, 405.75],
        152: [127.89, 143.91, 343.41, 359.43, 375.45, 420.45, 436.47, 452.49, 497.49, 513.51, 529.53, 592.63, 608.65],
        153: [106.62, 323.96, 361.78, 377.80, 415.62, 478.72, 494.74, 516.54, 532.56],
        154: [256.01, 272.03, 293.83, 309.85, 630.01, 646.03],
        155: [127.99, 144.01, 160.03, 181.83, 197.85, 415.51, 431.53, 453.33, 469.35, 485.37, 507.17, 544.99],
        156: [419.09, 440.89, 456.91, 472.93, 536.03, 557.83, 579.63, 595.65],
    }
    for pn, wy in want39_my.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R39 重排: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not any('Bold' in x['font'] for x in sp)
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/多余加粗/右缘异常' % pn)
    caps39_my = {
        151: [(300.92, '图 CO 4.3：展示扩展图表'), (646.72, '图 CO 4.3-1：水平扩展图表（示例）')],
        152: [(285.12, '图 CO 4.4：在表格中嵌入图表组件')],
        153: [(264.52, '图 CO 4.5：嵌入说明')],
        154: [(226.72, '图 CO 5.1：展示小倍数图'), (600.82, '图 CO 5.1-1：含小倍数图的屏幕页面（示例）')],
        155: [(386.22, '图 CO 5.2：在一页上展示相关图表')],
        156: [(358.72, '图 CO 5.2-1：展示比率树的页面（示例）')],
    }
    for pn, cs in caps39_my.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l151 = _lines(151)
    check(any('在图 CO 4.3-1 中' in t for t in l151) and not any('在 图' in t for t in l151),
          'p151 交叉引用异常')
    l152 = _lines(152)
    check(any('参见图 CO 4.4。' in t for t in l152) and any('同一基准做指数化' in t for t in l152)
          and any('演示时，说明由演讲者口头给出。' in t for t in l152),
          'p152 交叉引用/跨页孤行异常')
    l153 = _lines(153)
    check(l153[0].startswith('说明应直接对应所讨论的图表') and any('见图 CO 4.5。' in t for t in l153),
          'p153 跨页断句未归位')
    l154 = _lines(154)
    check(any('25 张' in t for t in l154) and any('见图 CO 5.1-1。' in t for t in l154)
          and not any(t.startswith('，') for t in l154), 'p154 数字/交叉引用/禁则异常')
    l155 = _lines(155)
    check(any('（见图 CO 5.2）。' in t for t in l155) and any('投资回报率（ROI）' in t and '见图 CO 5.2-1。' in t for t in l155)
          and not any(('一致缩放' in t or '缩放标记' in t) for t in l155), 'p155 重复图/术语不统一')
    l156 = _lines(156)
    check(any('另见统一规则 UN 2.3' in t for t in l156), 'p156 UN 2.3 引用拆行')
    for pn, label, target in (
        (154, '“校验——确保视觉完整性”', 68),
        (156, 'UN 2.3“统一图例和标签的位置”', 33),
    ):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        check(len(boxes) == 1 and sum(link.get('page') == target - 1
              and link['from'].intersects(boxes[0]) for link in page.get_links()) == 1,
              'R109 p%d「%s」跳转异常' % (pn, label))
    # R42 p141–p150 对比英文版：R19 间距重排 + 禁则/编号拆行/术语与目录联动统一
    want42 = {
        141: [127.88, 143.89, 360.34, 376.36, 392.38, 414.18, 430.2, 524.27, 540.29, 556.31],
        142: [127.88, 143.89, 345.38, 361.39],
        143: [142.15, 163.96, 179.98, 196.0, 217.79, 314.14, 330.16, 408.57, 610.17, 626.19],
        144: [287.07, 303.09, 319.11, 535.44, 551.46, 629.95, 645.97],
        145: [287.07, 303.09, 319.11, 535.44, 613.97, 629.99, 646.01, 662.03],
        146: [287.07, 303.09, 319.11, 335.13, 551.24, 567.26, 583.28, 605.07, 621.09],
        147: [127.97, 165.8, 181.82, 197.84, 367.89, 383.91, 599.18, 615.2, 631.22],
        148: [290.5, 306.52, 322.54, 338.56, 376.37],
        149: [371.07, 387.09, 573.28, 589.3, 611.1, 632.89, 648.91],
        150: [106.62, 122.64, 144.43, 160.45, 176.47],
    }
    for pn, wy in want42.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R42 重排: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not any('Bold' in x['font'] for x in sp)
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/多余加粗/右缘异常' % pn)
    caps42 = {
        141: [(300.91, '图 EX 4.2：添加偏差'), (713.11, '图 EX 5.1：展示树状结构')],
        142: [(285.11, '图 EX 5.2：展示聚类'), (518.40, '图 EX 5.3：展示相关性')],
        143: [(549.81, '图 CO 1.1：使用小字号')],
        144: [(226.71, '图 CO 1.2：使用小尺寸组件'), (475.91, '图 CO 1.3：使用小尺寸视觉元素')],
        145: [(226.71, '图 CO 2.1：使用窄页边距'), (475.91, '图 CO 2.2：减少空白')],
        146: [(226.71, '图 CO 3.1：添加数据点'), (491.81, '图 CO 3.2：添加维度')],
        147: [(338.61, '图 CO 4.1：展示叠加图'), (569.91, '图 CO 4.1-1：使用不同数值轴的折线与柱形叠加图（示例）')],
        148: [(261.32, '图 CO 4.1-2：使用同一数值轴的柱形与折线叠加图（示例）'), (603.30, '图 CO 4.1-3：直接标出偏差的叠加柱形图（示例）')],
        149: [(310.71, '图 CO 4.1-4：直接标出偏差的叠加条形图（示例）'), (544.01, '图 CO 4.2：展示多层图')],
        150: [(406.61, '图 CO 4.2-1：水平多层图（示例）'), (644.31, '图 CO 4.2-2：垂直多层图（示例）')],
    }
    for pn, cs in caps42.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l141 = _lines(141)
    check(any('EX 5 阐明原因' in t for t in _lines(141)) and any('CO 5.2“在一页上展示相关图表”）。' in t for t in l141),
          'p141 章名/交叉引用异常')
    l142 = _lines(142)
    check(any('洞察，见图 EX 5.2。' in t for t in l142) and any('见图 EX 5.3。' in t for t in l142),
          'p142 术语/交叉引用异常')
    l143 = _lines(143)
    check(any('“统一”章节' in t for t in l143) and any('使用小尺寸组件' in t for t in l143)
          and any('信息密度越高，越需要把所有视觉元素' in t for t in l143)
          and not any(('小部件' in t or '采用 统一' in t or '「统一」' in t) for t in l143), 'p143 术语/断行异常')
    l145 = _lines(145)
    check(any('（见图 CO 2.1）' in t for t in l145) and any('（见图 CO 2.2）' in t for t in l145)
          and any('12 个' in t for t in l145), 'p145 编号/量词拆行')
    l147 = _lines(147)
    check(any('相同的类别轴。' in t for t in l147) and not any(t == '。' for t in l147)
          and any('销售利润率' in t for t in l147) and not any('销售回报率' in t for t in l147),
          'p147 句号孤行/术语异常')
    l148 = _lines(148)
    check(any('（见图 CO 4.1-3 和图 CO 4.1-4）。' in t for t in l148), 'p148 交叉引用拆行')
    l149 = _lines(149)
    check(any('CO 4.2 展示多层图' in t for t in l149)
          and any('语义化情景设计' in t for t in l149) and any('相同的刻度。' in t for t in l149)
          and not any(('多层图表' in t or '次级图表' in t or '主图表' in t) for t in l149),
          'p149 术语/断行异常')
    l150 = _lines(150)
    check(any('在图 CO 4.2-1 和图 CO 4.2-2 中' in t for t in l150) and any('第三层用针形图展示相对偏差。' in t for t in l150)
          and any('可组合四层或更多层。' in t for t in l150),
          'p150 交叉引用/术语异常')
    check(any('阐明原因 141' in t for t in _lines(13)) and any('图 CO 4.2：展示多层图 149' in t for t in figure_labels[161])
          and any('水平多层图（示例） 150' in t for t in figure_labels[161])
          and any('垂直多层图（示例） 150' in t for t in figure_labels[161]),
          'p13 目录 / p161 图表索引联动异常')
    check(any('EX 5.1 展示树状结构' in t for t in l141)
          and '三个或更多维度' in doc[145].get_text()
          and any('主图和辅图按类别轴对齐' in t for t in l149), 'R108 树状结构、维度或多层图用语异常')
    toc161 = ''.join(figure_labels[161])
    check('图 CO 4.1-3：直接标出偏差的叠加柱形图（示例）' in toc161
          and '图 CO 4.1-4：直接标出偏差的叠加条形图（示例）' in toc161,
          'R108 p161 叠加图图题未同步')
    toc13 = doc[12]
    check('减少空白 145' in toc13.get_text() and '在一页上展示相关图表 155' in toc13.get_text(),
          'R108 p13 目录条名未同步')
    for number, title, target, y in (
        ('CO 2', '最大化利用空间 144', 144, 394),
        ('CO 3', '添加数据 145', 145, 433),
    ):
        links = [link for link in toc13.get_links() if abs(link['from'].y0 - y) < 2
                 and link.get('page') == target - 1]
        check(sorted(toc13.get_textbox(link['from']).strip() for link in links) == [number, title],
              'R108 p13 %s 跳转异常' % number)
    page141 = doc[140]
    co52_boxes = page141.search_for('CO 5.2“在一页上展示相关图表”')
    check(len(co52_boxes) == 1 and sum(link.get('page') == 154
          and link['from'].intersects(co52_boxes[0]) for link in page141.get_links()) == 1
          and not any(link.get('page') == 153 for link in page141.get_links()),
          'R108 p141 CO 5.2 跳转异常')
    # R44 p131–p140 对比英文版：R19 间距重排 + 禁则/编号拆行/项目符号/目录联动统一
    want44 = {
        131: [495.41, 511.43],
        132: [124.01, 145.82, 437.71, 459.5],
        133: [124.01, 145.82, 437.71, 453.73, 475.52, 491.54],
        134: [442.93, 458.95],
        135: [388.0, 404.02],
        136: [129.05, 145.08, 239.38, 255.4, 441.6, 457.62, 473.64, 489.66, 505.68, 568.78, 584.8, 600.82],
        137: [255.72, 271.73, 293.53, 325.23, 341.25, 372.95, 394.75, 457.85, 473.87, 489.89, 505.91, 527.71, 543.73],
        138: [106.9, 122.92, 340.68, 356.7, 372.72, 394.52, 410.54, 643.48, 659.5, 675.52],
        139: [106.62, 128.41, 361.65, 377.67, 456.18, 472.2, 493.99, 510.02],
        140: [127.89, 143.91, 159.93, 175.95, 407.95, 423.97, 486.57, 502.59],
    }
    for pn, wy in want44.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R44 重排: %s' % (pn, ys))
        ls = _lines(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and not any('Bold' in x['font'] for x in sp)
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/多余加粗/右缘异常' % pn)
    caps44 = {
        131: [(437.11, '图 EX 1.2-21：嵌套行（示例）'), (672.00, '图 EX 1.2：使用恰当的表格类型')],
        132: [(391.40, '图 EX 1.2-22：时间序列表（示例）'), (706.50, '图 EX 1.2-23：偏差表（示例）')],
        133: [(391.40, '图 EX 1.2-24：交叉表（示例）')],
        134: [(414.30, '图 EX 1.2-25：组合表（示例 1）')],
        135: [(358.70, '图 EX 1.2-26：组合表（示例 2）'), (705.60, '图 EX 1.2-27：组合表（示例 3）')],
        136: [(412.30, '图 EX 2.1：替换饼图和环形图')],
        137: [(226.70, '图 EX 2.2：替换圆形仪表、速度表')],
        138: [(280.40, '图 EX 2.3：替换雷达图和漏斗图'), (583.20, '图 EX 2.4：替换意大利面图')],
        139: [(302.20, '图 EX 2.5：替换交通灯'), (682.70, '图 EX 3.1：优先采用定量表示')],
        140: [(348.50, '图 EX 3.2：在演示中避免文字幻灯片'), (659.50, '图 EX 4.1：添加情景')],
    }
    for pn, cs in caps44.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l131 = _lines(131)
    check(any('参见图 EX 1.2。' in t for t in l131) and any('兼具多种分析用途' in t for t in l131), 'p131 交叉引用拆行')
    l132 = _lines(132)
    check(sum('净销售额' in t for t in l132) == 2 and any('不同情景及其偏差' in t for t in l132),
          'p132 交叉引用/拆词')
    l133 = _lines(133)
    check(any('净销售额' in t for t in l133) and any('11 月（Nov）' in t for t in l133)
          and any('1–11 月累计（Jan_Nov）' in t for t in l133), 'R107 p133 交叉表或组合表说明异常')
    l134 = _lines(134)
    check(any('图 EX 1.2-26 的行列出计算方案中的各项度量' in t for t in l134)
          and any('两个年份下均设四个季度列和一个年度合计列' in t for t in l134), 'p134 主谓拆行')
    l135 = _lines(135)
    check(any('图 EX 1.2-27 沿用图 EX 1.2-26 的行项目' in t and '上年（PY）' in t for t in l135)
          and any('实际（AC）' in t for t in l135),
          'p135 主谓/代码拆行')
    l136 = _lines(136)
    check(any('CH 3.3“避免在地图中使用误导性的着色区域”' in t for t in l136)
          and any('不超过两到三个。与柱形图' in t for t in l136)
          and any('速度表、雷达图和意大利面图' in t for t in l136)
          and any('参见图 EX 2.2。' in t for t in l136)
          and not any(t.startswith(('、', '。')) for t in l136)
          and not any(('意大利面条图' in t or '速度计可视化' in t) for t in l136),
          'p136 禁则/编号/术语异常')
    l137 = _lines(137)
    check(sum(1 for t in l137 if t.startswith('• ')) == 3
          and any('在 1914 年写道' in t for t in l137)
          and any('有利和不利的数值区间' in t for t in l137)
          and any('与条形图相比' in t for t in l137)
          and any('矩形网格上的图表更易绘制，也更易理解。”' in t for t in l137)
          and not any(t.strip() in ('解。”', '年前写道') for t in l137),
          'p137 项目符号/引文断行异常')
    l138 = _lines(138)
    check(any('包含三四条以上交叉线的图表' in t for t in l138)
          and any('在联机分析系统中' in t for t in l138)
          and any('见图 EX 2.4。' in t for t in l138)
          and any('偏差大小与决策无关' in t for t in l138)
          and not any('在在' in t for t in l138), 'p138 译文/断词/交叉引用异常')
    l139 = _lines(139)
    check(any('在这些情况下，交通灯只用于指示状态。' in t for t in l139)
          and any('改用条形图' in t for t in l139)
          and any('EX 3 替换不恰当的表示方式' in t for t in l139)
          and any('见图 EX 2.5。' in t for t in l139)
          and any('见图 EX 3.1。' in t for t in l139)
          and not any(t.startswith('，') for t in l139), 'p139 禁则/交叉引用异常')
    l140 = _lines(140)
    check(any('文字内容还需要阅读和理解，见图 EX 3.2。' in t for t in l140) and any('见图 EX 4.1。' in t for t in l140),
          'p140 交叉引用异常')
    l13 = ''.join(_lines(13))
    l160 = ''.join(figure_labels[160])
    check('替换圆形仪表、速度表 136' in l13 and '在演示中避免文字幻灯片 140' in l13
          and '添加比较 140' in l13 and '图 EX 3.2：在演示中避免文字幻灯片 140' in l160
          and '替换仪表盘、速度计' not in l13 and '避免在演示中使用文字幻灯片' not in l13 + l160
          and '添加对比 140' not in l13,
          'p13 目录 / p160 图表索引联动异常')
    toc_page = doc[12]
    for label in ('EX 3', '替换不恰当的表示方式 139'):
        check(sum(link.get('page') == 138 and toc_page.get_textbox(link['from']).strip() == label
                  for link in toc_page.get_links()) == 1, 'R107 p13「%s」链接异常' % label)
    page136 = doc[135]
    ch33_boxes = page136.search_for('CH 3.3“避免在地图中使用误导性的着色区域”')
    check(len(ch33_boxes) == 1 and sum(link.get('page') == 71
          and link['from'].intersects(ch33_boxes[0]) for link in page136.get_links()) == 1,
          'R107 p136 CH 3.3 链接异常')
    # R45 p91–p100 对比英文版：R19 间距重排 + 译文/项目符号/加粗/编号拆行/标点统一
    want45 = {
        91: [289.41, 305.43, 327.22, 419.3, 441.09, 674.31, 690.33],
        92: [106.9, 286.61, 302.63, 318.64, 387.4, 403.42, 479.4, 495.42, 511.44, 527.46, 549.26, 565.28],
        93: [286.61, 302.63, 318.64, 553.0, 629.3, 645.32],
        94: [286.61, 308.4, 324.42, 527.1, 543.12, 619.2],
        95: [256.0, 272.02, 288.04],
        96: [138.08, 159.88, 175.9, 197.71, 213.73, 275.38, 297.18, 313.2, 335.0, 351.02, 367.04, 388.84, 404.86, 514.2, 535.99, 552.01, 573.82, 589.84, 605.86, 627.66],
        97: [256.0, 272.02],
        98: [],
        99: [106.62, 122.64, 184.61, 200.63, 216.64, 232.66, 248.68, 270.48, 286.5, 302.52, 324.32, 398.11, 414.13, 435.93, 457.72, 473.75, 489.77, 505.79, 521.81, 537.83, 553.85, 569.87, 585.89, 601.91, 617.93],
        100: [305.81, 321.83, 343.63, 365.43, 381.45, 397.47, 413.48, 429.5, 445.52, 461.54, 477.56, 493.59, 509.61, 525.63, 547.43, 569.23, 585.25, 601.27],
    }
    for pn, wy in want45.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R45 重排: %s' % (pn, ys))
        ls = _lines(pn)
        bold = [x['text'].strip() for x in sp if 'Bold' in x['font'] and x['text'].strip()]
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/右缘异常' % pn)
        if pn == 96:
            check(bold == ['表达'], 'p96 加粗范围异常: %s' % bold)
        elif pn == 143:
            check(bold == ['凝练'], 'p143 加粗范围异常: %s' % bold)
        elif pn in (99, 100):
            check(sorted(bold) == sorted(['水平类别轴：', '柱形：', '图例：', '数据标签：'])
                  and sum(1 for t in ls if t.startswith('• ')) == 4,
                  'p%d 项目符号/加粗标签异常: %s' % (pn, bold))
        else:
            check(not bold, 'p%d 多余加粗: %s' % (pn, bold))
    caps45 = {
        91: [(228.32, '图 ST 2.3：构建互不重叠的结构维度'), (614.71, '图 ST 3.1：构建穷尽论点')],
        92: [(264.52, '图 ST 3.2：在图表和表格中构建穷尽结构')],
        93: [(226.71, '图 ST 4.1：使用演绎推理'), (491.81, '图 ST 4.2：使用归纳推理')],
        94: [(226.71, '图 ST 5.1：在报告中可视化结构'), (497.81, '图 ST 5.2：在表格中可视化结构')],
        95: [(226.71, '图 ST 5.3：在注释中可视化结构')],
        97: [(226.71, '图 EX 1.1：使用恰当的图表类型')],
        98: [(714.30, '图 EX 1.1-1：用于时间序列和结构分析的图表类型（概念性）')],
        100: [(259.71, '图 EX 1.1-2：单柱形图（示例）')],
    }
    for pn, cs in caps45.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l91 = ''.join(_lines(91))
    check('图 ST 3.1 左侧缺少“旧产品、新地点”这一选项' in l91 and '称为 MECE 结构' in l91
          and '合计应达到百分之百。' in l91 and 'Figure' not in l91,
          'p91 译文/拆行异常')
    l92 = ''.join(_lines(92))
    check('参见表达原则 EX 1.1“使用恰当的图表类型”和 EX 1.2“使用恰当的表格类型”' in l92,
          'p92 编号/空格异常')
    l93 = ''.join(_lines(93))
    check('各组互不重叠，合起来覆盖所有相关方面' in l93 and 'collectively exhaustive' not in l93,
          'p93 未译英文')
    l94 = ''.join(_lines(94))
    check('图 ST 5.2 右侧的表格有三个行层级' in l94
          and '如表达规则 EX 1.2“使用恰当的表格类型”所建议的那样' in l94,
          'p94 拆行/空格异常')
    l95 = ''.join(_lines(95))
    check('图 ST 5.3: ' not in l95 and '图 ST 5.3：在注释中可视化结构' in l95
          and '参照统一规则 UN 2.4“统一注释”' in l95
          and '并按 UN 5.1“统一突出显示标记”' in l95,
          'p95 标点/编号/空格异常')
    l96 = ''.join(_lines(96))
    check('表达——选择恰当的视觉呈现' in l96 and '表达涵盖在报告中' in l96
          and '凝练原则 CO 4“添加视觉组件”和 CO 5“添加视觉元素”' in l96
          and '以及 x-y 图、散点图和气泡图（两个数值轴），见图 EX 1.1。' in l96
          and 'EX 1.1 使用恰当的图表类型' in l96 and 'EX 1.1 使用合适的图表类型' not in l96
          and '使用合适的图表类型' not in ''.join(_lines(97)),
          'p96/p97 标题/编号/术语异常')
    l97 = ''.join(_lines(97))
    check('图 EX 1.1-1 的图表选择矩阵有助于' in l97, 'p97 不必要换行')
    l99 = ''.join(_lines(99))
    check('按 UN 3.3“统一时间段，使用水平坐标轴”' in l99
          and '见图 EX 1.1-2。' in l99
          and '根据 UN 3.3，必要时可用类别宽度' in l99
          and '按 UN 3.1“统一度量”' in l99
          and '统一规则 UN 2.3“统一图例和标签的位置”' in l99
          and '统一 规则' not in l99
          and not any(t.strip() == 'UN' for t in _lines(99)),
          'p99 编号/空格异常')
    l100 = ''.join(_lines(100))
    check('每段代表一个数据系列。Excel 将每个柱形段称为一个“数据点”' in l100
          and '按 UN 2.3“统一图例和标签的位置”' in l100
          and '统一 规则' not in l100
          and not any(t.strip() == 'UN' for t in _lines(100)),
          'p100 括注/编号/空格异常')
    # R46 p121–p130 对比英文版：R19 间距重排 + 禁则/拆行/项目符号与加粗 + 译名与 p160 图目录联动
    def _sp46(pn, lo=90, hi=790):
        return [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() and lo < sp['origin'][1] < hi and abs(sp['size'] - 12.0) < 0.05]
    def _lines46(pn, lo=90, hi=790):
        return [''.join(sp['text'] for sp in ln['spans']).strip()
                for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] if ln['spans'] and lo < ln['spans'][0]['origin'][1] < hi]
    want46 = {
        121: [124.01, 140.03, 161.84, 177.86, 431.0, 447.02, 463.04],
        122: [344.5, 389.5, 405.52, 421.54, 443.34, 459.36, 481.16],
        123: [418.61, 434.63, 456.43],
        124: [438.01, 454.03, 475.83, 497.63, 513.64, 529.66, 551.47, 573.27, 618.27, 634.29, 650.31],
        125: [106.91, 399.31, 421.11, 437.13, 453.15, 469.17],
        126: [124.01, 400.61, 416.63, 432.64, 454.45, 470.47],
        127: [361.61, 377.63, 393.64, 415.45, 437.25],
        128: [124.01, 140.03, 161.84, 441.5, 457.52, 479.33, 495.35],
        129: [366.4, 411.4, 427.42, 443.44, 465.23, 481.25],
        130: [465.11, 481.13, 502.93, 518.95],
    }
    for pn, wy in want46.items():
        sp = _sp46(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R46 重排: %s' % (pn, ys))
        ls = _lines46(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/右缘异常' % pn)
        check(not any(t in t2 for t in ('见 图', '参见 图') for t2 in ls),
              'p%d 交叉引用仍含多余空格' % pn)
    check([x['text'].strip() for x in _sp46(124) if 'Bold' in x['font']] == ['高度：', '水平线：'],
          'p124 加粗标签与英文版不符')
    check(all('Bold' not in x['font'] for pn in range(121, 131) if pn != 124 for x in _sp46(pn)),
          'p121–p130 出现多余加粗')
    dots124 = [x for x in _sp46(124) if x['text'].strip() == '•']
    check(len(dots124) == 2 and all(abs(x['bbox'][0] - 61.6) < 0.1 for x in dots124),
          'p124 项目符号数量/位置异常')
    caps46 = {
        121: [(381.70, '图 EX 1.2-9：“百分比”列（示例）')],
        122: [(315.30, '图 EX 1.2-10：合计列（示例）')],
        123: [(372.30, '图 EX 1.2-11：层级列（示例）')],
        124: [(376.70, '图 EX 1.2-12：嵌套列（示例）')],
        125: [(353.00, '图 EX 1.2-13：列标题行（示例）'), (714.90, '图 EX 1.2-14：度量行（示例）')],
        126: [(354.20, '图 EX 1.2-15：结构行（示例）')],
        127: [(315.30, '图 EX 1.2-16：“其中”行（示例）'), (699.39, '图 EX 1.2-17：剩余行（示例）')],
        128: [(392.20, '图 EX 1.2-18：“百分比”行（示例）')],
        129: [(315.30, '图 EX 1.2-19：合计行（示例）')],
        130: [(418.80, '图 EX 1.2-20：层级行（示例）')],
    }
    for pn, cs in caps46.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l121 = _lines46(121)
    check(any('见图 EX 1.2-9。' in t for t in l121)
          and any('数值通常用粗体突出，' in t for t in l121)
          and any('（见 X）' in t for t in l121), 'p121 引用/词内断行异常')
    l122 = _lines46(122)
    check(any('层级列' == t for t in l122)
          and any('构建层级的原则见“结构化——组织内容”一章。' in t for t in l122)
          and any('在图 EX 1.2-11 中' in t for t in l122), 'p122 标题/章节引用/空格异常')
    l123 = _lines46(123)
    check(any('嵌套列' == t for t in l123)
          and any('实际（AC）和计划（PL）两列' in t for t in l123)
          and not any('柱形图' in t for t in l123), 'p123 标题/术语/代码拆行异常')
    l125 = _lines46(125)
    check(any('与合计行（见下文）一样，' in t for t in l125)
          and any('见图 EX 1.2-14）。' in t for t in l125), 'p125 引文/引用拆行异常')
    l126 = _lines46(126)
    check(any('在图 EX 1.2-16 中' in t for t in l126)
          and not any(t.strip() == '）。' for t in l126), 'p126 引用拆行/孤立右括号异常')
    l127 = _lines46(127)
    check(any('汇总到剩余行' in t for t in l127) and any('前 7 的国家各占一行' in t for t in l127),
          'p127 术语/数字拆行异常')
    l128 = _lines46(128)
    check(any('“百分比”行可显示毛利占销售额的比例' in t for t in l128)
          and any('见图 EX 1.2-19）。' in t for t in l128), 'p128 引号/引用断行异常')
    l129 = _lines46(129)
    check(any('构建层级的原则见“结构化——组织内容”一章。' in t for t in l129)
          and any('见图 EX 1.2-20 中的附加间隙 B）。' in t for t in l129)
          and not any('Organize content' in t for t in l129), 'p129 英文残留/引用拆行异常')
    l130 = _lines46(130)
    check(any('可用较宽的间隙分隔这些行组' in t for t in l130)
          and any('见图 EX 1.2-21 中的附加间隙 B）。' in t for t in l130),
          'p130 术语/引用拆行异常')
    all121_130 = ''.join(t for pn in range(121, 131) for t in _lines46(pn))
    check(not any(k in all121_130 for k in ('分层柱形图', '嵌套列形图', '柱标题行', '其余行',
                                            '“占……百分比”行', 'Organize content',
                                            '更宽的间距', '附加间距', '加宽间距')),
          'p121–p130 仍存旧译名或英文残留')
    l160 = ''.join(t.replace('） ', '）') for t in figure_labels[160])
    check('图 EX 1.2-13：列标题行（示例）125' in l160
          and '图 EX 1.2-17：剩余行（示例）127' in l160
          and '图 EX 1.2-18：“百分比”行（示例）128' in l160
          and not any(k in l160 for k in ('柱标题行（示例）', '其余行（示例）', '“占……百分比”行（示例）')),
          'p160 图目录联动异常')
    # R47 p101–p110 对比英文版：R19 间距重排 + 项目符号/加粗/断行/译文与术语修复
    want47 = {
        101: [106.62, 122.64, 391.81, 407.82, 423.84, 445.64, 461.66, 477.68, 493.7, 515.5, 531.52],
        102: [361.59, 377.63, 399.42, 421.22, 437.24, 453.26, 469.28, 485.3, 501.32, 517.34, 533.36, 549.38, 565.39],
        103: [361.59, 377.63, 393.64, 409.66, 425.68, 447.48, 469.28, 485.3, 501.32, 523.11],
        104: [316.0, 332.02, 348.04, 364.06, 586.59, 602.61],
        105: [127.9, 143.92, 165.73, 181.75, 197.77, 213.79, 235.58, 251.6, 273.4, 289.42, 305.44, 327.23, 349.04, 365.06, 381.08, 397.1, 413.12, 429.14, 445.16, 461.18, 477.2, 493.22],
        106: [106.9, 122.92, 634.99, 651.01, 667.03],
        107: [126.61, 142.63, 158.65, 180.46, 196.48, 212.5, 228.52, 250.31, 266.33, 282.35, 304.15, 320.17, 341.97, 432.0, 448.02, 469.82, 491.61, 507.63, 523.65, 539.67, 555.69, 571.72, 587.74, 603.76, 619.78, 635.8],
        108: [370.51, 386.53, 408.33, 430.13, 446.14, 462.16, 478.18, 494.2, 510.22, 526.24, 542.26, 558.29, 580.09, 601.89, 617.91, 633.93],
        109: [106.9, 399.4, 415.42, 437.22, 453.23, 469.25, 491.06, 512.86, 528.88],
        110: [361.59, 383.4, 405.2, 421.22, 437.24, 453.26, 469.28, 485.3, 501.32, 517.34, 533.36],
    }
    for pn, wy in want47.items():
        sp = _sp(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R47 重排: %s' % (pn, ys))
        ls = _lines(pn)
        bold = [x['text'].strip() for x in sp if 'Bold' in x['font'] and x['text'].strip()]
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/右缘异常' % pn)
        if pn in (102, 105, 107, 108, 110):
            check(sum(1 for t in ls if t.startswith('• ')) == 4 and len(bold) == 4,
                  'p%d 项目符号/加粗标签异常: %s' % (pn, bold))
        elif pn in (103, 104):
            check(len(bold) == 1, 'p%d 加粗标签缺失: %s' % (pn, bold))
        else:
            check(not bold, 'p%d 多余加粗: %s' % (pn, bold))
    caps47 = {
        101: [(345.51, '图 EX 1.1-3：堆积柱形图（示例）')],
        102: [(315.31, '图 EX 1.1-4：分组柱形图与参考情景三角形（示例）')],
        103: [(315.31, '图 EX 1.1-5：显示相对偏差的水平针形图（示例）')],
        104: [(286.71, '图 EX 1.1-6：增长瀑布图（示例）'), (557.21, '图 EX 1.1-7：水平偏差瀑布图（示例）')],
        106: [(350.81, '图 EX 1.1-8：折线图（示例）'), (588.61, '图 EX 1.1-9：带选择性数据标签的折线图（示例）')],
        108: [(324.51, '图 EX 1.1-10：单条形图（示例）')],
        109: [(353.01, '图 EX 1.1-11：堆积条形图（示例）')],
        110: [(315.31, '图 EX 1.1-12：分组条形图与参考情景三角形（示例）')],
    }
    for pn, cs in caps47.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:12]))
    l101 = ''.join(_lines(101))
    check('见图 EX 1.1-4 下方图表' in l101 and '见统一规则 UN 4.1“统一情景分析”' in l101
          and '随时的发展' not in l101, 'p101 断行/空格异常')
    l102 = ''.join(_lines(102))
    check(re.search(r'统一规则\s*UN 4\.1“统一情景分析”', l102)
          and '统一规则 UN 2.3“统一图例和标签的位置”' in l102
          and '主要情景' not in l102, 'p102 编号/术语异常')
    l103 = ''.join(_lines(103))
    check('2024 年末、2025 年末和 2026 年末' in l103
          and '见图 EX 1.1-6' in l103 and '图EX' not in l103, 'p103 年份/编号拆行异常')
    l104 = ''.join(_lines(104))
    check('图 EX 1.1-6' in l104 and '图 EX 1.1-7' in l104 and '图EX' not in l104,
          'p104 图题空格异常')
    l105 = ''.join(_lines(105))
    check('数据墨水比更优' in l105 and '数据墨水比率' not in l105
          and '统一规则 UN 3.3“统一时间段”' in l105
          and '标注在折线标记下方。' in l105, 'p105 脚注/编号/断句异常')
    l106 = ''.join(_lines(106))
    check(l106.startswith('折线图通常只需标注重点数据')
          and '折线标记。' not in l106, 'p106 跨页承接异常')
    l107 = ''.join(_lines(107))
    check('参见统一规则部分“结构分析”。' in l107
          and 'UN 3.4“统一结构维度，使用垂直坐标轴”' in l107
          and 'UN 2.3“统一图例和标签的位置”' in l107
          and '统一图例的位置”' not in l107, 'p107 译文/编号异常')
    l108 = ''.join(_lines(108))
    check('以及标签”，正值标签' not in l108
          and '堆积条形图（简称：堆积条）' in l108
          and '见单条形图' in l108 and '单式条形图' not in l108
          and '参见单一条形图' not in l108, 'p108 残句/术语异常')
    l109 = ''.join(_lines(109))
    check('UN 4.1“统一情景分析”' in l109 and '与单条形图相同' in l109,
          'p109 编号/断行异常')
    l110 = ''.join(_lines(110))
    check('UN 4.1“统一情景分析”' in l110 and '见单条形图' in l110
          and '主要情景' not in l110, 'p110 编号/术语异常')
    for pn in range(101, 111):
        t = ''.join(_lines(pn))
        check('统一 规则' not in t and '参见 图' not in t and '图EX' not in t,
              'p%d 空格体例异常' % pn)
    # R48 p111–p120 对比英文版：R19 间距重排 + 项目符号/加粗 + 禁则/拆行/译名与 p160 图目录联动
    def _sp48(pn, lo=90, hi=790):
        return [sp for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if sp['text'].strip() and lo < sp['origin'][1] < hi and abs(sp['size'] - 12.0) < 0.05]
    def _lines48(pn, lo=90, hi=790):
        return [''.join(sp['text'] for sp in ln['spans']).strip()
                for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] if ln['spans'] and lo < ln['spans'][0]['origin'][1] < hi]
    want48 = {
        111: [361.61, 377.63, 393.64, 409.66, 425.68, 447.49, 469.29, 485.31, 501.33, 517.35],
        112: [335.29, 357.08, 373.1, 389.12, 666.0, 682.02],
        113: [123.91, 139.93, 155.95, 171.97, 193.77, 488.4, 504.43, 526.23, 542.25, 616.8, 632.82],
        114: [344.5, 360.52, 635.8, 651.82],
        115: [106.9, 122.92, 138.94, 202.04, 218.06, 234.08, 255.88, 277.68, 293.7, 309.72, 354.72, 370.73, 392.54, 414.34, 430.36, 446.38, 462.4, 478.42, 494.44, 510.46, 526.48, 542.5, 558.52],
        116: [105.19, 150.19, 166.21, 188.0, 209.8, 533.71, 549.73, 571.52],
        117: [361.61, 377.63, 654.11, 675.9, 691.92],
        118: [361.61, 383.41, 399.43, 421.23, 437.25],
        119: [124.01, 400.61, 416.63, 438.43, 454.45, 470.47, 486.49],
        120: [361.61, 377.63, 393.64, 415.45],
    }
    for pn, wy in want48.items():
        sp = _sp48(pn)
        ys = sorted(set(round(x['origin'][1], 2) for x in sp if x['color'] == 0x4b4d4f))
        check(len(ys) == len(wy) and all(abs(a - b) < 0.06 for a, b in zip(ys, wy)),
              'p%d 正文行基线未按 R48 重排: %s' % (pn, ys))
        ls = _lines48(pn)
        check(not [t[:10] for t in ls if t and (t[0] in NO_START_CH or t[0].isspace())]
              and not [t[-10:] for t in ls if t and t[-1] in '（《「『“‘(']
              and all(x['bbox'][2] <= (534.35 if pn % 2 else 506.35) + ITALIC_PAD for x in sp),
              'p%d 禁则/行首空格/右缘异常' % pn)
        check(not any(t in t2 for t in ('见 图', '参见 图', '在 图') for t2 in ls),
              'p%d 交叉引用仍含多余空格' % pn)
    bolds48 = {111: ['计算瀑布图：'], 112: ['垂直偏差瀑布图：'], 113: ['注：'],
               115: ['宽度：', '对齐方式：', '垂直分隔线与间隙：']}
    for pn, wb in bolds48.items():
        check([x['text'].strip() for x in _sp48(pn) if 'Bold' in x['font']] == wb,
              'p%d 加粗标签与英文版不符' % pn)
    check(all('Bold' not in x['font'] for pn in range(111, 121) if pn not in bolds48 for x in _sp48(pn)),
          'p111–p120 出现多余加粗')
    dots115 = [x for x in _sp48(115) if x['text'].strip() == '•']
    check(len(dots115) == 3 and all(abs(x['bbox'][0] - 89.9) < 0.1 for x in dots115),
          'p115 项目符号数量/位置异常')
    caps48 = {
        111: [(315.32, '图 EX 1.1-13：垂直针形图（示例）')],
        112: [(307.72, '图 EX 1.1-14：计算瀑布图（示例）'), (636.82, '图 EX 1.1-15：垂直偏差瀑布图（示例）')],
        113: [(441.92, '图 EX 1.1-16：底部显示剩余条形的单条形图（示例）')],
        114: [(315.32, '图 EX 1.1-17：散点图（示例）'), (606.62, '图 EX 1.1-18：气泡图（示例）')],
        116: [(487.32, '图 EX 1.2-1：行标题列（示例）')],
        117: [(315.32, '图 EX 1.2-2：情景列（示例）'), (607.82, '图 EX 1.2-3：偏差列（示例）')],
        118: [(315.32, '图 EX 1.2-4：时间列（示例）'), (683.32, '图 EX 1.2-5：度量列（示例）')],
        119: [(354.22, '图 EX 1.2-6：结构列（示例）')],
        120: [(315.32, '图 EX 1.2-7：“其中”列（示例）'), (661.42, '图 EX 1.2-8：剩余列（示例）')],
    }
    for pn, cs in caps48.items():
        for y, c in cs:
            check(has(pn, c, 11.0, x=(89.9 if pn % 2 else 61.6), y=y), 'p%d 图题 %s 异常' % (pn, c[:14]))
    l111 = ''.join(_lines48(111))
    check('垂直针形图（示例）' in l111 and '销售额和 EBIT）' in l111 and '见图 EX 1.1-14。' in l111,
          'p111 图题/引用/代码拆行异常')
    l112 = ''.join(_lines48(112))
    check('（例如 2025 年 1 月和 2026 年 1 月）' in l112 and 'PY 和 AC）' in l112
          and '见图 EX 1.1-15。' in l112 and '垂直瀑布图的基本组件与单条形图相同。连接线把一根条形的末端与下一根条形的起点相连。' in l112,
          'p112 引用/禁则/词内断行异常')
    l113 = ''.join(_lines48(113))
    check('见图 EX 1.1-16 中的间隙 C）。' in l113
          and '底部显示剩余条形的单条形图（示例）' in l113 and '见图 EX 1.1-17。' in l113,
          'p113 引用/图题异常')
    l114 = ''.join(_lines48(114))
    check('见图 EX 1.1-18。' in l114 and '连续时间线' in l114, 'p114 引用/词内断行异常')
    l115 = ''.join(_lines48(115))
    check('“统一”章节' in l115 and '参见图 EX 1.2-2 及后续图中的间隙 B1）' in l115
          and '参见图 EX 1.2-1 及后续图中的间隙 B2）' in l115
          and '数据位于行与列的交叉处' in l115, 'p115 空格/引用/词内断行异常')
    l116 = ''.join(_lines48(116))
    check('较宽的间隙（见图 EX 1.2-1 中的宽度 B2）' in l116
          and '情景列的排列顺序见统一规则 UN 4.1“统一情景分析”。' in l116
          and '多数情况下' in l116, 'p116 术语/空格/词内断行异常')
    l117 = ''.join(_lines48(117))
    check('偏差列' in l117 and '偏差柱' not in l117 and '时间列按时间顺序从左到右排列，例如 1 月、2 月、3 月' in l117,
          'p117 术语/空格/词内断行异常')
    l118 = ''.join(_lines48(118))
    check('较宽的间隔' not in l118 and '度量名称的长度' in l118
          and '（参见图 EX 1.2-5 中的宽度 B2）' in l118, 'p118 术语/引用/词内断行异常')
    l119 = ''.join(_lines48(119))
    check('结构列展示结构维度的类别' in l119 and '“其中”列' in l119
          and '（见图 EX 1.2-7）' in l119
          and '图 EX 1.2-7 中的 AL3.1 紧贴 AL3' in l119
          and '柱形图' not in l119, 'p119 术语/引用拆行异常')
    l120 = ''.join(_lines48(120))
    check('剩余列“其他成本”采用和其他度量列相同的列间距 B1。' in l120
          and '剩余项柱形图' not in l120 and '余数柱' not in l120 and '在 图' not in l120,
          'p120 术语/空格异常')
    all111_120 = ''.join(t for pn in range(111, 121) for t in _lines48(pn))
    check(not any(k in all111_120 for k in ('垂直引脚图', '剩余柱', '较宽的间隔', '在 图', '见 图', '参见 图', '例如1月')),
          'p111–p120 仍存旧译名或多余空格')
    l160 = ''.join(t.replace('） ', '）') for t in figure_labels[160])
    check('图 EX 1.1-16：底部显示剩余条形的单条形图（示例）113' in l160
          and '图 EX 1.1-13：垂直针形图（示例）111' in l160
          and '图 EX 1.2-3：偏差列（示例）117' in l160
          and '图 EX 1.2-6：结构列（示例）119' in l160
          and '图 EX 1.2-7：“其中”列（示例）120' in l160
          and '图 EX 1.2-8：剩余列（示例）120' in l160
          and '底部显示剩余柱' not in l160, 'p160 图目录联动异常')
    # R49 全局术语统一 + 196 条图目录/正文图题对齐 + 合规声明
    all_text = ''.join(doc[i].get_text() for i in range(169))
    for bad in ('值坐标轴', '数值坐标轴', '时间期间', '选择合适的可视化', '用于缩放的视觉化概念',
                '阴影线', '阴影图案', '带斜线的', '术语与缩写', '数据序列', '报告页面', '传递信息',
                '主要信息', '意大利面条图', '速度计', '结构平均的可视化', '结构索引的可视化',
                '结构归一化的可视化',
                '如 统一规则'):
        check(bad not in all_text, 'R49 全局残留旧译法: %s' % bad)
    check(not re.search(r'(?<!数)值轴', all_text), 'R49 仍存「值轴」（应统一「数值轴」）')
    for good in ('译自 IBCS Standards 2.0 英文版', '数值轴', '时间段', '视觉呈现', '斜线填充',
                 '术语和缩写', '圆形仪表', '仪表板', '数据系列', '报告页', '传达信息', '关键信息',
                 '结构化平均', '结构指数化', '结构化归一化'):
        check(good in all_text, 'R49 缺少统一译法: %s' % good)
    zh_pages = {pn: [ln.strip() for ln in doc[pn - 1].get_text().splitlines()]
                for pn in range(1, 170)}
    toc_fig = {code: (title, target) for rows in figure_rows.values()
               for code, title, target in rows}
    check(len(toc_fig) == 196, 'R49 图目录条目数=%d（应 196）' % len(toc_fig))
    mis = []
    for code, (title, pg) in toc_fig.items():
        ok = False
        for q in range(max(1, pg - 1), min(169, pg + 1) + 1):
            for ln in zh_pages[q]:
                if re.match(r'^图\s+' + re.escape(code) + r'\s*[：:]', ln):
                    rest = re.split(r'[：:]', ln, maxsplit=1)[1].strip()
                    if re.sub(r'\s+', '', rest) == re.sub(r'\s+', '', title):
                        ok = True
        if not ok:
            mis.append(code)
    check(not mis, 'R49 图目录与正文图题不一致: %s' % mis[:12])
    # R52 定义术语：正常字体 + 与字底留间距的波浪线（逐页对位）
    html_path = os.path.join(HERE, 'IBCS_Standards_2.0_CN.html')
    if os.path.exists(html_path):
        html = open(html_path, encoding='utf-8').read()
        check('font-style="italic"' not in html, 'R52 HTML 仍存斜体标记')
        check('text-decoration="underline"' not in html, 'R52 HTML 仍存下划线标记')
        n_wavy = html.count('class="wavy"') + len(re.findall(r'class="term(?: nowrap-term)?"', html))
        check(n_wavy == 601, 'R113 HTML 波浪线术语数=%d（应 601）' % n_wavy)
        secs = re.findall(r'<section class="page" id="p(\d+)">(.*?)</section>', html, re.S)
        check(len(secs) == 169, 'R52 HTML section 数=%d（应 169）' % len(secs))
        html_wavy = {int(pn): b.count('class="wavy"') + len(re.findall(r'class="term(?: nowrap-term)?"', b)) for pn, b in secs}
        pdf_wavy = {}
        for pn in range(1, 170):
            pdf_wavy[pn] = sum(
                1 for d in doc[pn - 1].get_drawings()
                if d['type'] == 's' and any(it[0] == 'c' for it in d['items'])
                and 0.4 <= min(d['rect'].width, d['rect'].height) <= 2.4
                and max(d['rect'].width, d['rect'].height) >= 10
            )
        bad_wavy = [(pn, html_wavy.get(pn, 0), pdf_wavy[pn]) for pn in range(1, 170)
                    if html_wavy.get(pn, 0) != pdf_wavy[pn]]
        check(not bad_wavy, 'R52 波浪线逐页对位失败: %s' % bad_wavy[:10])
    # R53 p8/p77 删除 SAY/STRUCTURE 英文括注，p77 波浪线随「构图」新位置迁移
    check(not has(8, 'SAY', 12.0) and not has(8, 'STRUCTURE', 12.0)
          and not has(77, 'SAY', 12.0) and not has(77, 'STRUCTURE', 12.0),
          'R53 p8/p77 仍残留 SAY/STRUCTURE 英文括注')
    check(has(8, '阐明（传达信息）与结构化（组织内容）部分的概念层面的原则，', 12.0, y=129.06),
          'R53 p8 首行文案/基线异常')
    check(has(77, '阐明（传达信息）与结构化（组织内容）部分的概念性构图原则，', 12.0, y=179.0)
          and has(77, '为构建连贯的叙事脉络奠定基础。', 12.0, y=195.02),
          'R53 p77 第二段文案/基线异常')
    check('<path class="wavy" d="M 377.70 182.10' in html,
          'R53 p77「构图」波浪线未随文案迁移')
    # R54 p11/p18/p157 SI 2.1 目录与图题译名统一
    check(has(11, '避免无意义的边框、阴影和伪 3D 17', 10.0, y=371.10),
          'R54 p11 目录 SI 2.1 译名/坐标异常')
    check(has(18, '图 SI 2.1：避免边框、阴影和伪 3D', 12.0, y=223.59)
          and has(157, '图 SI 2.1：避免边框、阴影和伪 3D', 11.0, y=188.69)
          and '图 SI 2.1：避免边框、阴影和伪 3D 18' in figure_labels[157],
          'R54 p18/p157 图题或图目录译名异常')
    check(not any(k in all_text for k in ('底纹', '伪三维', '无含义')),
          'R54 仍有 SI 2.1 旧译名残留')
    # R55 p16 首词加粗 + IBCS 后中文连排自然换行（下半页与图题坐标不动）
    check(any(sp['text'] == '简化' and 'Bold' in sp['font'] and abs(sp['origin'][1] - 146.09) < 0.06
              for bl in doc[15].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans']),
          'R55 p16 首段「简化」未加粗')
    check(has(16, 'IBCS 符号表示法制作新报告时，', 12.0, y=239.33)
          and has(16, '许多原则不必另行应用。修订现有报告时，这些原则仍然适用。', 12.0, y=255.36),
          'R55 p16 IBCS 后中文未连排或自然换行异常')
    check(has(16, '图 SI 1.1：避免杂乱的布局', 11.0, y=566.62)
          and has(16, 'SI 1 避免不必要的元素', 14.0, y=310.66),
          'R55 p16 下半页或图题坐标被改动')
    # R56 p24 首段「统一」加粗（用户截图指定）
    check(any(sp['text'] == '统一' and 'Bold' in sp['font'] and abs(sp['origin'][1] - 129.05) < 0.06
              for bl in doc[23].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans']),
          'R56 p24 首段「统一」未加粗')
    check(has(24, '涵盖在报告中应用语义化符号表示法的各个方面。这些原则由 Rolf Hichert', 12.0, y=129.05),
          'R56 p24 首段行内容/基线异常')
    # R57 p31 该段 5 行由语义强断改为按右缘 534.3 自然换行，波浪线随「情景」迁移
    check(has(31, '为提升一致性，当多个情景类别共同构成一个时间序列时，可使用“&”（和号），', 12.0, y=240.76)
          and has(31, '例如“AC&PL”（不含空格），表示一年中前 8 个月呈现实际值（AC），', 12.0, y=256.78)
          and has(31, '后 4 个月呈现计划值（PL）。当所有时间段均呈现多个情景类别时，使用“和”，', 12.0, y=272.80)
          and has(31, '例如“AC 和 PY”，表示一年中全部 12 个月同时呈现', 12.0, y=288.82)
          and has(31, '实际值（AC）与上一年值（PY）。', 12.0, y=304.84),
          'R57 p31 自然换行文案/基线异常')
    check('<path class="wavy" d="M 376.66 275.89' in html
          and '<path class="wavy" d="M 185.84 291.91' not in html,
          'R57 p31「情景」波浪线未随自然换行迁移')
    # R58 p85 两处「听众」→「受众」，全书 audience 译名统一
    check(not any('听众' in t for t in all_text),
          'R58 全书仍有「听众」残留')
    check(has(85, '受众自会感谢演讲者提供的信息。在结尾重复演示开头的关键信息有助于受众', 12.0, y=462.04),
          'R58 p85「受众」文案/基线异常')
    # R59 p41 改译补全借代、波浪线迁移；全书术语随 R101 更新
    check(has(41, '相对度量是两个绝对度量的商，例如“销售利润率”。实践中，', 12.0, y=557.40)
          and has(41, '常用的分母屈指可数：以“销售额”“销量”“员工人数”和“资本”', 12.0, y=573.42)
          and has(41, '为分母的相对度量，占了所有相对度量的大多数。', 12.0, y=589.44),
          'R59 p41 改译文案/基线异常')
    check('<path class="wavy" d="M 245.90 592.54' in html
          and '<path class="wavy" d="M 149.86 592.54' not in html,
          'R59 p41「相对度量」波浪线未随改译迁移')
    check(not any('销售回报率' in t for t in all_text)
          and all_text.count('销售利润率') == 5,
          'R101 全书「销售利润率」统一异常')
    # R61 p50 该段 4 行强断改 3 行自然换行（禁则不违、波浪线与后续段落坐标不动）
    check(has(50, '比较时，将不同时间段（主要是年度）的', 12.0, y=183.74)
          and has(50, '按时间升序排列，从左到右', 12.0, y=183.74)
          and has(50, '（水平坐标轴）或从上到下（垂直坐标轴），例如 PY（= AC 2025）、', 12.0, x=61.6, y=199.76)
          and has(50, 'FC 2026、PL 2027。', 12.0, x=61.6, y=215.78)
          and not has(50, '升序排列，从左到右（水平坐标轴）或从上到下（垂', 12.0),
          'R61 p50 自然换行文案/基线异常')
    check('<path class="wavy" d="M 277.46 186.83' in html
          and '<path class="wavy" d="M 157.60 258.92' in html
          and any('同一时间段内，各情景按形成时间排序。例如，先列 PL 2026，再列 FC 2026，' in t
                  for t in l50)
          and has(50, '最后列 AC 2026。', 12.0, x=61.6, y=271.83),
          'R61 p50「情景」波浪线或后续段落坐标异常')
    # R62 p62「差异标记」前两段改译（用户确认），行数/基线与第三段不动
    check(has(62, '用两条平行辅助线分别延伸两根柱或两条条形的末端', 12.0, x=61.6, y=422.41)
          and has(62, '两线之间的距离。', 12.0, x=61.6, y=438.43)
          and has(62, '放置差异标记时，应使其清晰突出相应差异，见图 UN 5.1-2。', 12.0, x=61.6, y=460.23)
          and not any('以能够清晰突出相应差异的方式' in t for t in all_text),
          'R62 p62 前两段改译文案/基线异常')
    check(has(62, '表示对业务议题（例如利润）具有有利影响的差异标记为绿色；表示对业务议题（例', 12.0, x=61.6, y=482.03)
          and has(62, '差异标记为蓝色。如需标明增减方向，可加三角箭头。', 12.0, x=61.6, y=514.07),
          'R62 p62 第三段或后续坐标被改动')
    # R63 p64 首段改译（用户确认），行数/基线与项目符号不动
    check(has(64, '用设计一致的方式突出显示单个值。突出显示椭圆是一个不错的选择，', 12.0, x=61.6, y=376.32)
          and has(64, '见图 UN 5.1-4。突出显示单个值的常见理由包括：', 12.0, x=61.6, y=392.34)
          and not any('合理理由例如' in t for t in all_text),
          'R63 p64 首段改译文案/基线异常')
    check(has(64, '如果关键信息指向图表、表格或图形中的特定', 12.0, x=163.6, y=419.84)
          and has(64, '可在图表或表格中补充数值，例如百分比。', 12.0, x=163.6, y=451.88),
          'R63 p64 项目符号被改动')
    # R64 p68 首段「校验」加粗（用户截图指定）
    check(any(sp['text'] == '校验' and 'Bold' in sp['font'] and abs(sp['origin'][1] - 142.16) < 0.06
              for bl in doc[67].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans']),
          'R64 p68 首段「校验」未加粗')
    check(has(68, '涵盖确保报告中视觉完整性的各个方面。', 12.0, y=142.16),
          'R64 p68 首段行内容/基线异常')
    # R65 p68「信息」合行、CH 1.1 首段自然换行、「其」指代消除（用户确认）
    check(has(68, '确保视觉完整性意味着报告以最真实、最易理解的方式呈现信息，', 12.0, x=61.6, y=163.96)
          and has(68, '避免误导性视觉元素。', 12.0, x=61.6, y=179.98)
          and not any('呈现信' in t for t in all_text),
          'R65 p68「信息」拆行未修复')
    check(has(68, '图表是直观比较数值的手段。操纵坐标轴会破坏图表阐明实际相互关系的目的。', 12.0, x=61.6, y=284.21),
          'R65 p68「其」指代未消除')
    check(has(68, '数值轴不从零开始的图表（“截断”坐标轴）本身并不“错误”，但此时', 12.0, x=61.6, y=360.41)
          and has(68, '视觉传达的信息与图表所依据的数值并不对应。因此，按照 ISO 24896 的要求，', 12.0, x=61.6, y=376.43)
          and has(68, '数值轴通常应从零开始。', 12.0, x=61.6, y=392.45),
          'R65 p68 CH 1.1 首段自然换行异常')
    check(any('每平方米降水量或人口密度' in t for t in l72)
          and any('销售利润率等数值与面积无关' in t for t in l72)
          and any('刻度相同的柱形或条形' in t for t in l72)
          and any('一座城市的位置' in t for t in l72)
          and not any('不同颜色的区域' in t or '地理空间方面的需要' in t or '有时甚至饼图' in t for t in all_text),
          'R66 p72 CH 3.3 改译或自然换行异常')
    check(has(72, '如果在一页上呈现多个相同单位的图表，应按 ISO 24896 的要求使用相同的刻度，', 12.0, x=61.6, y=517.71)
          and has(72, '见图 CH 4.1。在极端情况下，相同刻度可能并不可取。在这些例外情形下，', 12.0, x=61.6, y=533.73)
          and has(72, '使用刻度标记（见 CH 4.3 和 UN 5.2）可能会有帮助。', 12.0, x=61.6, y=549.75),
          'R66 p72 CH 4.1 首段自然换行异常')
    # R68 p78/p79 改译与全局术语统一
    check('无论是整体还是其中的各个部分' in doc[77].get_text()
          and '发现、解释、澄清、建议或其他陈述' in doc[77].get_text()
          and has(78, '善于传达信息的报告，能同时实现作者和受众双方的目标。', 12.0, x=61.6, y=316.81)
          and has(78, '不明确希望通过报告达成什么，就不要动手编制。最基本的目标是让读者了解', 12.0, x=61.6, y=393.11)
          and has(78, '一项有趣的发现。更高的目标是通过解释让受众理解一个问题。', 12.0, x=61.6, y=409.13)
          and has(78, '最终目标是推动受众就所提建议作出决策，并引发相应行动。', 12.0, x=61.6, y=425.15)
          and not any('沟通特定信息' in t or '信息传达式' in t or '清晰愿景' in t or '阐明观点' in t for t in all_text),
          'R68 p78 改译异常')
    check('先梳理现状，再解释当前问题，受众更容易理解开篇' in doc[78].get_text()
          and '把焦点引向关键信息。' in doc[78].get_text()
          and has(79, '梳理情况就是汇编并呈现相关事实。务必覆盖所有相关方面，并就事实', 12.0, x=89.9, y=402.01)
          and has(79, '达成共识。此时通常暂不描述当前问题，只呈现受众已知的事实与目标。', 12.0, x=89.9, y=418.03)
          and has(79, '建议以正面或广为认可的方式描述现状，以免过早引发异议。', 12.0, x=89.9, y=434.05)
          and has(79, '梳理情况之后，再引入影响受众的挑战或复杂情况。', 12.0, x=89.9, y=667.01)
          and has(79, '这一步应让所有人意识到一个有趣、关键甚至危险的问题。', 12.0, x=89.9, y=683.03)
          and not any('普遍共识' in t or '情况描述' in t or '给定的' in t for t in all_text),
          'R68 p79 改译异常')
    check(all_text.count('梳理情况') == 6 and '梳理情境' not in all_text
          and '情境' not in all_text and '复杂因素' not in all_text
          and has(12, '梳理情况 79', 10.0, y=471.4)
          and has(79, '图 SA 2.1：梳理情况', 11.0, x=89.9, y=607.21)
          and has(159, '图 SA 2.1：梳理情况', 11.0, x=89.9, y=162.29)
          and '图 SA 2.1：梳理情况 79' in figure_labels[159],
          'R68「梳理情况」全局统一异常')
    # R70 p87 四处改译 + storyline / collectively exhaustive 全局统一
    check(has(87, '涵盖组织报告内容的各个方面。组织内容就是让内容遵循逻辑', 12.0, y=147.52)
          and has(87, '结构，形成有说服力的叙事脉络。', 12.0, x=89.9, y=163.54)
          and has(87, '本章涵盖使用一致的元素、构建互不重叠的元素、构建完全穷尽的元素、', 12.0, x=89.9, y=185.34)
          and has(87, '构建层级结构，并以恰当方式呈现其结构。', 12.0, x=89.9, y=201.36)
          and has(87, '在图表、表格和文本中用来组织内容的列表与分组，无论由哪类元素', 12.0, x=89.9, y=279.11)
          and has(87, '（项目、术语、图片、符号等）构成，都应只包含一致的元素。一致性', 12.0, x=89.9, y=295.13)
          and has(87, '例如体现在项目、陈述、措辞，以及符号和图片的外观上。', 12.0, x=89.9, y=311.15)
          and not any('共同穷尽' in t or '叙事线索' in t or '恰当地将其结构可视化' in t
                      or '这例如涉及' in t for t in all_text),
          'R70 p87 四处改译异常')
    check(all_text.count('叙事脉络') == 4 and not any('叙事线' in t or '故事线' in t for t in all_text)
          and all_text.count('完全穷尽') == 8 and '共同穷尽' not in all_text
          and '相互穷尽' not in all_text and '穷举元素' not in all_text
          and has(77, '为构建连贯的叙事脉络奠定基础。', 12.0, x=89.9, y=195.03)
          and has(85, '判断整场演示的论述是否连贯，也能让演示首尾呼应。书面报告和仪表板的', 12.0, x=89.9, y=478.07)
          and has(92, '有助于撰写和呈现良好的叙事脉络。', 12.0, x=61.6, y=403.43)
          and has(93, '将论点按层级组织后，可视化这一结构，以使叙事脉络清晰透明。', 12.0, x=89.9, y=553.01),
          'R70 storyline/完全穷尽 全局统一异常')
    check(has(85, '参照统一规则 UN 2.4“统一注释”设计一致的注释，', 12.0, x=89.9, y=260.01)
          and has(85, '并按 UN 5.1“统一突出显示标记”采用标准化的注释引用，', 12.0, x=89.9, y=276.03)
          and has(85, '有助于读者更轻松、更快地理解注释。', 12.0, x=89.9, y=292.05)
          and has(95, '参照统一规则 UN 2.4“统一注释”设计一致的注释，', 12.0, x=89.9, y=256.01)
          and has(95, '并按 UN 5.1“统一突出显示标记”采用标准化的注释引用，', 12.0, x=89.9, y=272.03)
          and has(95, '有助于读者理解注释中的结构。', 12.0, x=89.9, y=288.05)
          and has(96, '它们清晰、诚实，不刻意', 12.0, x=61.6, y=297.19)
          and has(96, '突出显示，通常也不试图以视觉方式证明某个关键信息。', 12.0, x=61.6, y=313.21)
          and has(96, '评估图表时，要看它能否有效、', 12.0, y=351.03)
          and has(96, '恰当地传达预期的关键信息。', 12.0, x=61.6, y=367.05)
          and has(96, '本节讨论如何选择合适的图表和表格类型，并详细介绍不同的', 12.0, x=61.6, y=388.85)
          and has(96, '展示随时间发展（水平类别轴）的图表、', 12.0, x=61.6, y=573.83)
          and has(96, '（两个数值轴），见图 EX 1.1。', 12.0, x=61.6, y=605.87),
          'R72 p95/p96 改译异常')
    # R73 desirable/undesirable 全书统一「有利/不利」（含波浪线随词平移）
    check('合意' not in all_text and '理想' not in all_text
          and all_text.count('有利') == 11 and all_text.count('不利') == 11
          and any('对组织目标的影响是有利、不利还是中性？' in t for t in l42)
          and '有利影响用亮绿色，不利影响用深红色' in ''.join(l52)
          and '有利影响用绿色，不利影响用红色' in ''.join(l54)
          and has(62, '如亏损）具有不利影响的差异标记为红色。表示对业务议题中性或影响不明确的', 12.0, x=61.6, y=498.05)
          and has(63, '表示有利趋势的', 12.0, x=89.9, y=450.53)
          and '有利偏差用绿色，不利偏差用红色。' in l102
          and '有利偏差用绿色，不利偏差用红色。' in l110
          and has(137, '语义化着色用于突出当前值相对目标的偏差，例如用绿色表示有利偏差、', 12.0, x=107.9, y=325.24),
          'R73 有利/不利 全书统一异常')
    for x in (187.60, 223.60, 271.60):
        check(f'<path class="wavy" d="M {x:.2f} 581.92' in html, 'R87 p42 影响术语波浪线未对位')
    impact_terms = doc[53].search_for('影响', clip=pymupdf.Rect(61, 565, 507, 615))
    impact_waves = [d['rect'] for d in doc[53].get_drawings()
                    if any(item[0] == 'c' for item in d['items'])]
    check(sum(any(abs(rect.x0 - term.x0) < 0.3 and abs(rect.x1 - term.x1) < 0.3
                  and term.y0 < rect.y0 < term.y1 + 2
                  for rect in impact_waves) for term in impact_terms) == 2,
          'R99 p54 两处「影响」波浪线未对位')
    # R74 p107 译法与术语一致性优化
    check(has(107, '根据统一规则 UN 3.4“统一结构维度，使用垂直坐标轴”，具有', 12.0, x=89.9, y=126.62)
          and has(107, '结构轴从上到下列出产品、国家等结构类别。', 12.0, x=89.9, y=212.5)
          and has(107, '类别顺序取决于分析目的，参见统一规则部分“结构分析”。', 12.0, x=89.9, y=228.52)
          and has(107, '水平针或', 12.0, x=89.9, y=266.34)
          and has(107, '垂直图表类型分组如下：', 12.0, x=89.9, y=341.98)
          and has(107, '同类分析中，类别宽度（参见图 EX 1.1-10 中的宽度 A）应保持一致。', 12.0, x=107.9, y=507.65)
          and not any('使用垂直轴”' in t or '水平针形标记' in t or '归组' in t or '这些组件的顺序' in t
                      or '对应分析中的类别宽度' in t or '参见统一规则部分中关于' in t for t in all_text),
          'R74 p107 译法与术语一致性异常')
    check('<path class="wavy" d="M 414.77 129.71' in html
          and '<path class="wavy" d="M 137.85 269.43' in html
          and '<path class="wavy" d="M 402.77 129.71' not in html
          and '<path class="wavy" d="M 173.85 269.43' not in html,
          'R74 p107 波浪线平移异常')
    # R75 p110 机翻/病句修正与 p102 对齐
    check('以垂直轴为类别轴' in l110 and '展示结构分析中的相对偏差' in l110
          and '从类别轴伸出，长度与相对偏差的大小对应' in l110
          and '针头的填充样式表示主情景' in l110
          and '长度 X' in l110 and '长度 X' in l102,
          'R75/R104 p102/p110 针形图说明异常')
    check(has(136, '速度表、雷达图和意大利面图等不恰当的视觉元素替换为更合适的图表类型。',
              12.0, x=61.6, y=145.08)
          and '速度表可视化' not in all_text,
          'R76 p136 速度表术语异常')
    check(has(143, '凝练', 12.0, x=89.9, y=142.16)
          and has(143, '提高信息密度，是指报告在一页内就包含理解当前情况或关键信息', 12.0, x=89.9, y=163.96)
          and has(143, '所需的全部信息。按“统一”章节的建议，采用一致的语义化符号表示法，', 12.0, x=89.9, y=179.98)
          and has(143, '信息密度越高，越需要把所有视觉元素、视觉组件和符号尽可能做小，', 12.0, x=89.9, y=314.15)
          and has(143, '同时仍保持清晰可读。印刷材料、屏幕显示和投影幻灯片各自的技术要求不同。', 12.0, x=89.9, y=330.17)
          and has(143, 'CO 1.1 使用小字号', 13.0, x=89.9, y=388.18)
          and not any(k in all_text for k in ['相应情况', '技术参数', '使用小字体', '所建议的一致语义化', '「']),
          'R77 p143 加粗与译法异常')
    # R78 全局译文 review 轻量收口：术语回填、专名、确定性错译与译腔
    check('塔夫特，爱德华' not in all_text and '泽拉兹尼，吉恩' not in all_text
          and 'Tufte, Edward' in all_text and 'Zelazny, Gene' in all_text
          and 'ABC 公司' not in all_text and 'IBCS® 认证分析师' in all_text,
          'R78 专名修正异常')
    check('用数据标签替代网格线和数值轴 19' in all_text
          and '链接注释 84' in all_text and '剩余行（示例）127' in l160
          and all(t in idx for t in ('刻度标记', '针形标记', '行｜百分比', '行｜合计', '完全穷尽', '归一化｜结构化')),
          'R78/R87 目录或索引回填异常')
    check('把过宽的页边距、' in all_text and '请用完整的句子表达' in all_text
          and '用词越准确，信息就越清楚。' in doc[82].get_text() and '还得逐字读、用心想' not in all_text
          and '35 节短课，每节 5–10 分钟。' in all_text
          and not any(k in all_text for k in ('以便被理解', '字面意义上地', '易于消化', '分析和/或', '两条条的长度')),
          'R78 译腔/错译修正异常')
    check(has(3, '已写入', 12.0, x=89.9, y=201.41)
          and 'ISO 24896《商业报告符号表示法》' in all_text,
          'R82 p3 ISO 24896 段未对齐')
    # R79 并列三项 presentations 定稿「演示文稿」
    check('制作清晰报告、演示文稿与仪表板的原则' in all_text
          and '为制作清晰的报告、演示文稿和仪表板' in all_text
          and '在报告、演示文稿和仪表板中应避免使用此类字体。' in all_text
          and '报告、演示文稿和仪表板，无论是整体' in doc[77].get_text()
          and '每份报告、演示文稿、仪表板以及每个页面' in all_text
          and '报告、演示文稿和仪表板' in doc[166].get_text()
          and has(8, '演示文稿和仪表板）', 9.0)
          and '更好地理解报告、演示文稿' in all_text,
          'R79 并列三项「演示文稿」未对齐')
    check('报告、演示和仪表板' not in all_text and '报告、仪表板和演示中' not in all_text
          and '每份报告、演示、仪表板' not in all_text,
          'R79 正文仍存并列三项旧译「演示」')
    # R91 p3 复核引言断行与译文
    p3_lines = [''.join(sp['text'] for sp in ln['spans'])
                for bl in doc[2].get_text('dict')['blocks'] for ln in bl.get('lines', [])
                if ln['spans'] and ln['spans'][0]['size'] > 11]
    p3_txt = '\n'.join(p3_lines)
    p3_continuous_text = ''.join(p3_lines)
    check(all(x in p3_lines for x in (
        '国际商业沟通标准（IBCS®）为制作清晰的报告、演示文稿和仪表板提供原则：',
        '采用标准化符号表示法，并配以有说服力的构图。',
        '就符号表示法而言，IBCS 提出的核心原则已写入国际标准',
        'ISO 24896《商业报告符号表示法》。该标准发布后，这些原则从行业社群的提议',
        '正式成为规范性依据。因此，IBCS 2.0 的符号表示法以该标准为权威依据，',
        '并与之保持一致；超出标准范围的内容，则继续提供实用说明、示例与延伸。',
        '再运用 IBCS 构图原则，报告便能形成有说服力的叙事，推动读者采取行动。',
        'IBCS 原则涵盖七个领域，可概括为缩写“SUCCESS”。',
        '运用这七项原则，可以让商业沟通更清晰：',
    )), 'R91 p3 引言断行异常: %s' % p3_txt[:600])
    check(not any(k in p3_txt for k in ('内部制定的关键原则已被纳入', '社区驱动的提案', '规范性参考',
                                         '从业界共同提出的建议', '可供遵循的规范依据',
                                         '以该标准为权威依据并保持一致', '对标准未涵盖的内容',
                                         '引人入胜的叙述', '由缩写“SUCCESS”表示的七个领域',
                                         '范围的实用解释、示例和扩展')),
          'R82/R83 p3 仍存旧译')
    # R83 p3 七标签橙色 + 七条冒号前标题加粗 + 两处机翻味润色
    p3_bold = [sp['text'] for bl in doc[2].get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] for sp in ln['spans']
               if 'Bold' in sp['font'] and abs(sp['size'] - 12.0) < 0.05 and sp['origin'][1] < 690]
    check(p3_bold == ['避免杂乱：', '应用语义化符号表示法：', '确保视觉完整性：',
                      '提高信息密度：', '选择恰当的视觉呈现：', '组织内容：', '传达信息：'],
          'R83 p3 七条冒号前标题加粗异常: %s' % p3_bold)
    check(all(k in p3_continuous_text for k in (
              '报告应剔除冗余、分散注意力或纯装饰性的组件。',
              '表达相同含义的组件应使用相同的视觉表示。',
              '内容应按一致的逻辑分类，各项互斥，合起来覆盖全部内容（完全穷尽）。',
          ))
          and '报告应排除冗余' not in p3_txt and '内容应遵循一致' not in p3_txt,
          'R83 p3 机翻味润色未生效')
    # R84 p3 七个橙色标签前加 SUCCESS 对应字母（S/U/C/C/E/S/S）
    r84_tags = [sp for sp in p3s if sp['color'] == 0xff6600 and abs(sp['size'] - 12.0) < 0.05
                and abs(sp['bbox'][0] - 120.4) < 0.2 and sp['origin'][1] < 690]
    check([sp['text'].strip() for sp in r84_tags] == labels,
          'R84 p3 七标签 SUCCESS 字母前缀异常: %s' % [sp['text'] for sp in r84_tags])
    check(''.join(sp['text'].strip()[0] for sp in r84_tags) == 'SUCCESS',
          'R84 p3 标签首字母序列未构成 SUCCESS')
    check(all(sp['bbox'][2] < 191.1 for sp in r84_tags),
          'R84 p3 标签加字母后侵入说明列: %s' % [round(sp['bbox'][2], 1) for sp in r84_tags])
    check(all(abs(sp['origin'][1] - (384.21 + 33.6 * i)) < 0.2 for i, sp in enumerate(r84_tags)),
          'R84 p3 标签基线错位')
    # R83 p4 逐句校对重排（禁拆词、译法与 p3/台账统一）
    p4_lines = [''.join(sp['text'] for sp in ln['spans'])
                for bl in doc[3].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] if ln['spans'] and ln['spans'][0]['size'] > 11]
    p4_txt = '\n'.join(p4_lines)
    check(all(x in p4_txt for x in (
        '公开发布，供公众使用。其评审与进一步完善',
        '关于无障碍要求的进一步指导，请参阅《网页内容无障碍指南 2.2》（WCAG 2.2）',
        '以及 ISO/IEC 23859:2023《信息技术——用户界面——使书面文本',
        '易于阅读和理解的要求与建议》。',
        '所有学科的书面表达形式都可以从两个层面来审视：符号表示法与构图。',
        '对小说家而言，前者是标准化的字母、单词和语法规则，后者才是他们自由创作的故事。',
        '作曲家依赖标准化的符号表示法体系记录其创作，例如一部交响乐；',
        '建筑师则依靠技术图纸中的标准化元素，把建筑构思落到纸上。',
        'SUCCESS 公式中的简化、统一和校验部分涵盖这些内容。随着 ISO 24896',
        '的发布，这些部分的原则不再作为备选提案提出，而是与这项国际标准保持一致',
        '的具体应用：引用其条款，并在实际落地需要更多指引的地方加以补充。',
        '构图体现报告撰写中的创造性部分。应用 IBCS 的构图原则，',
        '有助于形成有说服力的叙事，推动读者采取行动。',
        'SUCCESS 公式中的阐明、结构化、表达和凝练部分涵盖这些原则。',
        '阐明和结构化对应构图的概念层面，而表达和凝练对应视觉层面。',
        '本文件分为两部分：第一部分涵盖符号表示法，第二部分涵盖构图。')),
        'R83 p4 修订未生效: %s' % p4_txt[:600])
    check(not any(k in p4_txt for k in (
        '说，这意味着', '引人入胜的叙述', '促成行动', '相衔接的应用',
        '的就是这些内容', '的就是这些原则'))
          and not any(l.endswith(('对小说家来', '引用其条', '涵盖的就是这', '易于阅读和理解'))
                      or l.startswith(('曲家依赖', '些原则。', '款，并在'))
                      for l in p4_lines),
          'R83 p4 仍存拆词或旧译')
    # R85 p6 首句挪入 p5、p6 正文整页上移 27.5pt（页脚不动）
    p5_tail = [''.join(sp['text'] for sp in ln['spans'])
               for bl in doc[4].get_text('dict')['blocks'] if bl['type'] == 0
               for ln in bl['lines'] if ln['spans'] and ln['spans'][0]['size'] > 11
               and abs(ln['spans'][0]['origin'][1] - 651.67) < 0.2]
    check(p5_tail == ['作为企业报告符号表示法手册的一部分。'],
          'R85 p5 末行未承接 p6 挪入句: %s' % p5_tail)
    check(has(6, '视觉元素', 12.0, x=61.6, y=106.91)
          and not any('企业模板网格' in ''.join(sp['text'] for sp in ln['spans'])
                      for bl in doc[5].get_text('dict')['blocks'] if bl['type'] == 0
                      for ln in bl['lines']),
          'R85 p6 首行未改为小标题“视觉元素”')
    p6_vi = [sp for bl in doc[5].get_text('dict')['blocks'] if bl['type'] == 0
             for ln in bl['lines'] for sp in ln['spans']
             if sp['text'].strip() == 'vi' and abs(sp['size'] - 9.0) < 0.02]
    check(has(6, '视觉组件', 12.0, x=61.6, y=173.71)
          and has(6, '维度', 12.0, x=61.6, y=250.75)
          and len(p6_vi) == 1 and abs(p6_vi[0]['origin'][1] - 797.2) < 0.5,
          'R85 p6 正文未上移 27.5pt 或页脚被误移')
    check(sum(1 for pg in doc for bl in pg.get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans']
              if '开发并使用企业模板网格' in sp['text']) == 1,
          'R85 挪入句非全篇唯一')
    # R86 p5-p8 可读性重译（11 处）+ p8 上标 8 多余空格清理
    def pgtext(pn):
        return '\n'.join(''.join(sp['text'] for sp in ln['spans'])
                         for bl in doc[pn - 1].get_text('dict')['blocks'] if bl['type'] == 0
                         for ln in bl['lines'] if ln['spans'] and ln['spans'][0]['size'] > 11)
    t5, t6, t7, t8 = pgtext(5), pgtext(6), pgtext(7), pgtext(8)
    check(all(k in t5 for k in ('本文所说的商业沟通，是指通过报告共享商业信息，以支持分析和决策。',
                                '据此，我们把商业沟通的内容组织成一份份报告', '以传达明确观点为目的的报告',
                                '在口头演示场合', '预先设定的结论', '提炼', '这类交互式分析应用'))
          and not any(k in t5 for k in ('指的是报告', '划分为报告', '对演示文稿而言',
                                        '预先确定的信息', '寻找信息', '这些管理信息系统或仪表板')),
          'R86 p5 可读性重译未生效')
    check(all(k in t6 for k in ('分析视角', '相应的信息', '如标题、脚注、关键信息和注释',
                                 '维度是对数据点进行分类的一个方面', '每个维度下的具体项目称为类别'))
          and not any(k in t6 for k in ('分析视图', '相应信息')),
          'R86 p6 可读性重译未生效')
    check(all(k in t7 for k in ('各项对照及突出显示', '让报告更易读、更快看懂', '商业报告团队'))
          and not any(k in t7 for k in ('增强并加速理解', '业务报告团队')),
          'R86 p7 可读性重译未生效')
    check(all(k in t8 for k in ('概念层面的原则', '感知层面的原则', '语义层面的原则',
                                '等作者的研究成果。', '编制为本 2.0 版', '编制本 2.0 版',
                                '提升了标准质量', '也加入了推动这一国际公认标准持续发展的社群'))
          and not any(k in t8 for k in ('概念原则', '感知原则', '语义化原则', '等作者的工作',
                                        '筹备本 2.0 版', '转化为本 2.0 版', '社群的一员')),
          'R86 p8 可读性重译未生效')
    p8_sp8 = [sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
              for ln in bl['lines'] for sp in ln['spans']
              if sp['text'].strip() == '8' and abs(sp['size'] - 8.0) < 0.05
              and 185 < sp['origin'][1] < 205]
    p8_tufte = [sp for bl in doc[7].get_text('dict')['blocks'] if bl['type'] == 0
                for ln in bl['lines'] for sp in ln['spans']
                if 'Edward Tufte' in sp['text'] and abs(sp['size'] - 12.0) < 0.05]
    check(len(p8_sp8) == 1 and len(p8_tufte) == 1
          and abs(p8_sp8[0]['bbox'][0] - p8_tufte[0]['bbox'][2]) < 2.0,
          'R86 p8 上标 8 未紧贴 Edward Tufte')
    # R87 目录、索引及更正后的注释跳转。
    check(len(doc.get_toc()) == 16 and doc.get_toc()[-2][2] == 163, 'R87 PDF 书签不完整')
    definition = doc[10].search_for('定义 v')
    check(len(definition) == 1 and '定义 vi' not in doc[10].get_text()
          and [1, '定义', 5] in doc.get_toc()
          and any(link.get('page') == 4 and link['from'].intersects(definition[0])
                  for link in doc[10].get_links()), 'R87 定义目录或书签跳转错误')
    check(all(k in doc[3].get_text() for k in ('在保持一致、采用统一标准时效果最好。',
                                             'ISO 24896 有望成为')), 'R89 p4 译文语气有误')
    check(all(k in t7.splitlines() for k in (
        '及其他编写人员的重要资源，帮助组织维持高质量、有效且专业的商业沟通。',
        '它们通过视觉上连贯且可信的数据呈现，促成更优、更快的决策。',
        '这类手册通常由商业报告团队与设计团队协作制定。')), 'R90 p7 断行有误')
    check(has(24, 'Solid, outlined, hatched', 9.0)
          and has(24, 'understand reports, presentations and dashboards, 2019', 9.0),
          'R90 p24 脚注 14 缺英文原题')
    check('视觉元素呈现对某一情况的分析视角，无论是否配有相应的信息，均可独立存在。'
          in p6_lines, 'R90 p6 视觉元素定义仍有不必要断行')
    # R88 图内沿用英文底图，避免重新叠加中文标签。
    for pn, bounds, labels in (
        (75, (90, 165, 365, 285), ('销售额（百万欧元）', '已剔除汇率影响')),
        (113, (90, 230, 420, 410), ('利润（百万欧元）', '其余城市')),
    ):
        page = doc[pn - 1]
        figure_text = page.get_text(clip=pymupdf.Rect(*bounds))
        check(all(label not in figure_text for label in labels), 'R88 页 %d 图内仍有中文覆盖标签' % pn)
    for pn in (11, 12, 13, 163, 164, 165, 166):
        page = doc[pn - 1]
        links = page.get_links()
        check(bool(links) and all(0 < link.get('page', -1) < 169 for link in links),
              'R87 页 %d 存在无效导航' % pn)
    for pn in (38, 65):
        p = doc[pn - 1]
        check('SA 4.5“链接注释”' in p.get_text() and any(
            link.get('page') == 83 and abs(link['to'].y - 520) < 1 for link in p.get_links()),
            'R87 页 %d 未指向 SA 4.5' % pn)
    check(all(k not in all_text for k in ('结构化索引', '时间索引', '注明来源并链接注释', '父列形', '子列形')),
          'R87 存在旧术语')
    figure_index = doc[157]
    figure_entry = figure_index.search_for('图 UN 3.2-2')
    check(any('计划数据的视觉呈现' in t and 'UN 3.2-2' in t for t in _lines(158))
          and len(figure_entry) == 1
          and any(link.get('page') == 44 and link['from'].intersects(figure_entry[0])
                  for link in figure_index.get_links()),
          'R98 p158 图 UN 3.2-2 的图题或跳转异常')
    for pn, label, target in ((11, '统一结构分析', 58), (158, '滚动分析标签', 57),
                               (163, '滚动分析', 57), (164, '年内剩余期间分析', 57)):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        if len(boxes) == 1 and pn in (163, 164):
            boxes[0].x1 = 540
        check(len(boxes) == 1 and any(link.get('page') == target - 1 and link['from'].intersects(boxes[0])
                                      for link in page.get_links()),
              'R99 p%d「%s」链接异常' % (pn, label))
    check(any('年内剩余期间分析（YTG）涵盖从当前到本财年结束' in t for t in l57)
          and not any(t in all_text for t in ('移动分析', '年初至年末分析', '统一结构化分析')),
          'R99 术语或 YTG 定义异常')
    for pn, label, target in ((12, '避免组距不一致', 69), (12, '避免截断视觉组件', 70),
                              (12, '量级悬殊的数值', 70), (158, '参考三角箭头', 65),
                              (158, '避免组距不一致', 69), (158, '避免截断视觉组件', 70),
                              (158, '用创意图形呈现量级悬殊的数值', 70),
                              (163, '参考三角箭头', 65)):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        if len(boxes) == 1 and pn == 163:
            boxes[0].x1 = 298
        check(len(boxes) == 1 and any(link.get('page') == target - 1 and link['from'].intersects(boxes[0])
                                      for link in page.get_links()),
              'R100 p%d「%s」链接异常' % (pn, label))
    check('朝外的三角形' in ''.join(l67) and '图中只画出部分长度' in ''.join(l67)
          and not any('指向增长方向的离群值三角形' in t for t in l67),
          'R100 p67 离群值标记用法异常')
    check('若各值仅略偏离100%，可放大偏差' in ''.join(l68).replace(' ', '')
          and '类别标签放在100%线上' in ''.join(l68).replace(' ', ''),
          'R100 p68 截断坐标轴例外条件异常')
    # R101 p71–p80 译文、目录和跨页问句
    for pn, label, target in (
        (12, '对同一单位使用相同刻度', 72), (12, '使图表尺寸与数据相匹配', 73),
        (12, '展示通胀的影响', 74), (72, 'EX 2.1“替换饼图和环形图”', 136),
        (73, 'UN 5.2“统一刻度标记”', 66), (74, 'UN 5.3“统一离群值标记”', 67),
        (158, '对同一单位使用相同刻度', 72), (158, '使图表尺寸与数据相匹配', 73),
        (159, '展示通胀的影响', 74),
    ):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        check(len(boxes) == 1 and any(link.get('page') == target - 1 and link['from'].intersects(boxes[0])
                                      for link in page.get_links()),
              'R101 p%d「%s」链接异常' % (pn, label))
    check('他们只想' not in doc[77].get_text() and doc[78].get_text(sort=True).splitlines()[0].endswith('？')
          and '作出决策并据此行动？谁可能对关键信息持不同意见' in doc[78].get_text(),
          'R101 p78–p79 问句跨页异常')
    check('对数据作汇率调整' in doc[74].get_text()
          and '报告中的关键信息可就' in doc[79].get_text()
          and '请用完整的句子表达关键信息' in doc[79].get_text(), 'R101 p75/p80 译文异常')
    # R102 p81–p90 条文引用与相关标题
    for pn, label, target in (
        (82, 'UN 2.1“统一关键信息”', 27),
        (83, 'UN 1.1“统一术语和缩写”', 25),
        (83, 'UN 1.2“统一数字、单位与日期”', 26),
        (84, 'UN 5.1“统一突出显示标记”', 61),
        (85, 'UN 2.4“统一注释”', 38),
        (85, 'UN 5.1“统一突出显示标记”', 61),
        (89, 'UN 3.4“统一结构维度，使用垂直坐标轴”', 48),
    ):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        check(len(boxes) == 1 and sum(link.get('page') == target - 1 and link['from'].intersects(boxes[0])
                                      for link in page.get_links()) == 1,
              'R102 p%d「%s」链接异常' % (pn, label))
    check(has(83, 'SA 4.2 使用精准措辞', 13.0, x=89.9, y=266.69)
          and has(91, 'ST 3 构建完全穷尽的元素', 14.0, x=89.9, y=267.36), 'R102 p83/p91 标题异常')
    check(has(90, '编注：英文原版正文称“销货成本”，图中对应项为“变动成本”（Variable costs）。',
              10.0, x=61.6, y=544.72), 'R102 p90 编注异常')
    # R106 层级表格引用及恢复的图前说明
    hierarchy_rule = '条件允许时，同一上级类别下的各项应口径一致、互不重叠，并覆盖全部内容。'
    check(all(hierarchy_rule in doc[pn - 1].get_text() for pn in (122, 129)),
          'R106 p122/p129 层级说明异常')
    for pn in (122, 129):
        page = doc[pn - 1]
        label = '“结构化——组织内容”'
        check(any(link.get('page') == 86 and any(link['from'].intersects(rect)
                  for rect in page.search_for(label)) for link in page.get_links())
              and not any(link.get('page') == 14 for link in page.get_links()),
              'R106 p%d 结构化章节链接异常' % pn)
    check(any('列标题分两行显示，以适应较窄的列宽' in t for t in l125)
          and any('显示销售额、员工人数或权益' in t for t in l125),
          'R106 p125 图前说明或度量行异常')
    check(any('汇总行放在“其中”行上方' in t for t in l126),
          'R106 p126 汇总行与「其中」行的位置说明异常')
    # R105 图表译文与交叉引用
    for pn, label, target in (
        (116, 'UN 4.1“统一情景分析”', 49),
        (117, 'UN 3.3“统一时间段，使用水平坐标轴”', 46),
    ):
        page = doc[pn - 1]
        check(any(link.get('page') == target - 1 and any(link['from'].intersects(rect)
                  for rect in page.search_for(label)) for link in page.get_links()),
              'R105 p%d「%s」链接异常' % (pn, label))
    check('UN 2.3' not in l117 and '至少有一根基础条形和一根合计条形' in l111
          and '中间小计条形' in l111 and '为了涵盖所有类别' in l113,
          'R105 垂直瀑布图、剩余条形或时间列异常')
    check('数值列右对齐' in l115 and '对齐方式' in l115 and '数值列分开' in l116
          and '紧贴对应的汇总列右侧' in l119,
          'R105 列对齐方式或「其中」列异常')
    # R104 图表译文与交叉引用
    for pn, label, target in (
        (105, '“语义规则”', 24), (106, 'SI 5.3“避免不必要的标签”', 22),
        (107, 'UN 3.4“统一结构维度，使用垂直坐标轴”', 48),
    ):
        page = doc[pn - 1]
        check(any(link.get('page') == target - 1 and any(link['from'].intersects(rect)
                  for rect in page.search_for(label)) for link in page.get_links()),
              'R104 p%d「%s」链接异常' % (pn, label))
    check(not any(link.get('page') == 156 for link in doc[104].get_links())
          and not any(link.get('page') == 145 for link in doc[106].get_links()),
          'R104 p105/p107 仍保留错误跳转')
    check('至少有一根基础柱和一根合计柱' in l103 and '各期或各情景之间的偏差' in l104
          and '将垂直类别轴用作结构轴' in l107 and '与相应条形段的中心水平对齐' in l108
          and '可用引导线连接图例与对应的条形段' in l108,
          'R104 瀑布图或条形图译文异常')
    # R103 修订的条文链接与图表术语
    for pn, label, target in (
        (92, 'EX 1.1“使用恰当的图表类型”', 96),
        (92, 'EX 1.2“使用恰当的表格类型”', 115),
        (94, 'EX 1.2“使用恰当的表格类型”', 115),
        (95, 'UN 2.4“统一注释”', 38),
        (95, 'UN 5.1“统一突出显示标记”', 61),
        (96, 'CO 4“添加视觉组件”', 146),
        (99, 'UN 3.3“统一时间段，使用水平坐标轴”', 46),
        (99, '根据 UN 3.3', 46),
    ):
        page = doc[pn - 1]
        boxes = page.search_for(label)
        check(len(boxes) == 1 and sum(link.get('page') == target - 1 and link['from'].intersects(boxes[0])
                                      for link in page.get_links()) == 1,
              'R103 p%d「%s」链接异常' % (pn, label))
    check(not any(link.get('page') == 145 for link in doc[98].get_links()), 'R103 p99 仍误跳至 CO 4')
    check(has(115, 'EX 1.2 使用恰当的表格类型', 13.0, x=89.9, y=181.65)
          and '图 EX 1.2：使用恰当的表格类型 131' in figure_labels[160], 'R103 EX 1.2 标题与图目录异常')
    check('无需显示垂直数值轴' in l99 and '基础度量和比率' in l99
          and '可用引导线连接图例与对应的柱形段。' in l100, 'R103 p99/p100 译文异常')

    # R110 书末索引与资源页。
    check(all(label in idx for label in (
        '表｜组合', '偏差｜直接标出', '时间｜时间段', '数据｜实测', '数据｜计划',
        '图表｜水平针形图', '图表｜垂直针形图', '图表｜投资组合', '行｜结构', '完全穷尽的元素',
    )), 'R110 索引词条与正文不一致')
    check(idx.count('术语') == 1 and 'term / terminology' in idx
          and idx.count('报告') == 1 and 'report / reporting' in idx,
          'R110 索引重复词头未合并或丢失英文对照')
    for pn, count in ((163, 60), (164, 66), (165, 55), (166, 60)):
        page = doc[pn - 1]
        links = page.get_links()
        check(len(links) == count and all(
            page.get_textbox(link['from'] + (-1, -3, 1, 3)).strip()
            in {str(link['page'] + 1), ROMAN.get(link['page'] + 1)}
            for link in links
        ), 'R110 p%d 索引页码与跳转不一致' % pn)
    check(doc[167].get_text().count('分钟。') == 1, 'R110 p168 视频时长重复')
    for pn, count in ((167, 2), (168, 3)):
        original = en_toc_doc[pn - 1]
        expected = [(link['uri'], link['from']) for link in original.get_links()
                    if link.get('uri') and not original.get_textbox(link['from']).strip()]
        actual = [(link['uri'], link['from']) for link in doc[pn - 1].get_links() if link.get('uri')]
        check(len(expected) == count and all(link in actual for link in expected),
              'R110 p%d 图片链接缺失或错位' % pn)
    print('通过 %d 项 / 失败 %d 项' % (passed, len(failed)))
    for f in failed[:30]:
        print('  FAIL:', f)
    if len(failed) > 30:
        print('  ... 还有 %d 条' % (len(failed) - 30))
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
