# IBCS Standards 2.0 · 中文版

[IBCS（International Business Communication Standards，国际业务沟通标准）](https://www.ibcs.com/ibcs-version-2-0/) 2.0 版的中文翻译，以及可重新导出 PDF 的重排源文件。

> **非官方翻译**。IBCS 2.0 于 2026-06-11 由 IBCS Association 发布，与 ISO 24896:2026《Notation for business reporting》对齐；原文以 CC BY-SA 4.0 许可发布，IBCS® 是 IBCS Institute 的注册商标。本仓库译文仅供学习参考，如与原文有出入，以[英文原版](https://www.ibcs.com/ibcs-version-2-0/)为准。

## 内容

| 文件 | 说明 |
|---|---|
| [`IBCS_Standards_2.0_CN.pdf`](IBCS_Standards_2.0_CN.pdf) | 中文版成品（169 页） |
| `IBCS_CN重排源文件/` | 可编辑的重排源文件：HTML、每页矢量底图 SVG、字体、导出与校验脚本 |
| [`IBCS_Standards_2.0.pdf`](IBCS_Standards_2.0.pdf) | 英文原版（对照用） |

## 重排源文件

```
IBCS_CN重排源文件/
├─ IBCS_Standards_2.0_CN.html   ← 主源文件（169 个 <section class="page">，一页一个）
├─ assets/p001.svg … p169.svg   ← 每页的矢量底图（图表、线条、图片；已剥离文字）
├─ fonts/SarasaGothicSC-Regular.ttf / -Bold.ttf
├─ 导出PDF.py                   ← 一键重新导出 PDF
├─ 校验.py                      ← 成品校验脚本
└─ 说明.md                      ← 修缮细则
```

- **改文字**：在 HTML 中搜原文，直接改 `<text>…</text>`；每页是一个 `<section class="page" id="pN">`，`id` 即页码。
- **改字体/字号/颜色**：属性写在 `<text>` 的 `font-size`、`fill` 上；换字体改 `<style>` 的 `@font-face`，并替换 `fonts/` 文件。
- **改图表**：编辑 `assets/` 里对应页的矢量 SVG。

### 重新导出 PDF

```bash
pip install pymupdf
python 导出PDF.py                    # 覆盖上一级目录的成品 PDF
python 导出PDF.py D:\out\new.pdf     # 导出到指定位置
python 校验.py                       # 导出后校验，须显示「失败 0 项」
```

需要本机有 Chrome 或 Edge（找不到时设环境变量 `CHROME_PATH`）。

> 版式沿用原书：文字用绝对坐标逐行摆放，非自动换行。改文字后如果字数变化大，需要自己挪位置或拆行。

## 许可

- 原文：© 2026 IBCS Association，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode)。
- 本译文及重排源文件：同样以 CC BY-SA 4.0 发布，全文见 [LICENSE](LICENSE)。
- 字体：Sarasa Gothic SC，SIL OFL 1.1。
