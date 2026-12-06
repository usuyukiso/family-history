"""Ссылки по идентификаторам: [A1000], [P1000] и [текст](P1000).

Хук MkDocs. До сборки находит все страницы, имя файла которых начинается
с ID («A1000-…md», «P1000-…md»), и на каждой странице заменяет ссылки по ID
на обычные относительные Markdown-ссылки. Дальше MkDocs сам превращает их
в адреса сайта, поэтому base url в тексте не нужен.

  [A1000]            -> [A1000](../sources/archives/A1000-….md "название")  (код без скобок)
  [A1000][A1006]     -> те же ссылки через пробел: «A1000 A1006»
  [P1000]            -> [Евдокия Лапина](P1000-….md)  (для персон, мест PLC и фамилий SUR — имя)
  [текст](P1000)     -> [текст](P1000-….md)
  «- [A1000]» в разделе «## Источники» -> «- 1709 — A1000 — название» (на телефоне нет
  всплывающей подсказки, поэтому название пишется рядом обычным текстом)
  В разделе «## Источники» (кроме страниц источников) каждая строка начинается
  с года документа (из начала его названия), строки идут от ранних к поздним;
  строки без года (сайты без даты, заметки) — в конце, в прежнем порядке.

Неизвестный ID даёт предупреждение; `mkdocs build --strict` на нём падает.
"""

import logging
import posixpath
import re

import yaml

log = logging.getLogger("mkdocs.hooks.id_links")

PREFIXES = "FAM|PLC|SUR|EV|DB|P|F|D|A|B|W|N|L|I|M|V|O"
FILE_ID = re.compile(rf"^((?:{PREFIXES})\d{{4}})-")
BARE = re.compile(rf"(?<!\w)\[((?:{PREFIXES})\d{{4}})\](?!\()")
ADJACENT = re.compile(rf"(\[(?:{PREFIXES})\d{{4}}\])(?=\[(?:{PREFIXES})\d{{4}}\](?!\())")
TARGET = re.compile(rf"\]\(((?:{PREFIXES})\d{{4}})\)")
FENCE = re.compile(r"^(```|~~~)")
SOURCE_ITEM = re.compile(rf"^- \[((?:{PREFIXES})\d{{4}})\]\s*$")
ID_ANY = re.compile(rf"\[((?:{PREFIXES})\d{{4}})\]")
YEAR_LEAD = re.compile(r"^(\d{4}(?:\s*[–/-]\s*\d{2,4})?(?:-е)?)\s+")

_pages = {}  # ID -> (src_uri, подпись, всплывающая подсказка)
_years = {}  # ID -> (год для подписи, первый год, последний год)


def _front_matter(text):
    if not text.startswith("---"):
        return {}
    try:
        return yaml.safe_load(text.split("---", 2)[1]) or {}
    except yaml.YAMLError:
        return {}


def on_files(files, config):
    _pages.clear()
    _years.clear()
    for f in files.documentation_pages():
        m = FILE_ID.match(posixpath.basename(f.src_uri))
        if not m:
            continue
        pid = m.group(1)
        if pid in _pages:
            log.warning("ID %s встречается дважды: %s и %s", pid, _pages[pid][0], f.src_uri)
        meta = _front_matter(f.content_string)
        title = str(meta.get("title") or meta.get("name") or pid)
        label = title if pid.startswith(("P", "SUR")) else pid
        _pages[pid] = (f.src_uri, label, title)
        year = _year_of(title, meta.get("document_date"))
        if year:
            _years[pid] = year
    return files


def _year_of(title, document_date):
    """Год документа: начало названия («1709 …», «1872–1877 …», «1930-е …»), иначе document_date."""
    m = YEAR_LEAD.match(title)
    if m:
        label = re.sub(r"\s+", "", m.group(1))
    else:
        d = str(document_date or "")
        m = re.match(r"\d{4}(?:[–/]\d{2,4})?", d)
        if not m:
            return None
        label = m.group(0)
    first = re.search(r"\d{4}", label).group(0)
    rest = re.findall(r"\d{2,4}", label)[1:]
    last = rest[-1] if rest else first
    if len(last) < 4:
        last = first[: 4 - len(last)] + last
    return label, int(first), int(last)


def _sort_sources(lines):
    """Раздел «## Источники»: год в начале строки, строки по годам (без года — в конце)."""
    out, block = [], []

    def flush():
        dated, undated = [], []
        for line in block:
            ids = [i for i in ID_ANY.findall(line) if i in _pages]
            years = [_years[i] for i in ids if i in _years]
            item = SOURCE_ITEM.match(line)
            if item and item.group(1) in _pages and not item.group(1).startswith(("P", "PLC", "SUR")):
                title = _pages[item.group(1)][2]
                if item.group(1) in _years:
                    title = YEAR_LEAD.sub("", title, count=1)
                line = f"{line.rstrip()} — {title}"
            if not years:
                undated.append(line)
                continue
            lo, hi = min(y[1] for y in years), max(y[2] for y in years)
            labels = {y[0] for y in years}
            label = labels.pop() if len(labels) == 1 else (str(lo) if lo == hi else f"{lo}–{hi}")
            dated.append((lo, hi, f"- {label} — {line[2:]}"))
        dated.sort(key=lambda t: (t[0], t[1]))  # sort устойчивый: при равных годах — порядок автора
        out.extend(t[2] for t in dated)
        out.extend(undated)
        block.clear()

    in_code, in_sources = False, False
    for line in lines:
        if FENCE.match(line.lstrip()):
            in_code = not in_code
        if not in_code and line.startswith("## "):
            in_sources = line[3:].strip() == "Источники"
        if in_sources and not in_code and line.startswith("- "):
            block.append(line)
            continue
        if block:
            flush()
        out.append(line)
    if block:
        flush()
    return out


def _rel(page, pid):
    if pid not in _pages:
        log.warning("%s: неизвестный ID %s", page.file.src_uri, pid)
        return None
    return posixpath.relpath(_pages[pid][0], posixpath.dirname(page.file.src_uri) or ".")


def on_page_markdown(markdown, page, config, files):
    def bare(m):
        pid = m.group(1)
        if not m.string[: m.start()].strip() and m.string[m.end() :].startswith(":"):
            return m.group(0)  # определение ссылки «[A1000]: …», не трогаем
        rel = _rel(page, pid)
        if rel is None:
            return m.group(0)
        _, label, title = _pages[pid]
        return f'[{label}]({rel} "{title.replace(chr(34), "")}")'

    def target(m):
        rel = _rel(page, m.group(1))
        return m.group(0) if rel is None else f"]({rel})"

    lines = markdown.split("\n")
    if not page.file.src_uri.startswith("sources/"):
        lines = _sort_sources(lines)
    out, in_code = [], False
    for line in lines:
        if FENCE.match(line.lstrip()):
            in_code = not in_code
        if not in_code:
            line = ADJACENT.sub(r"\1 ", line)
            line = TARGET.sub(target, BARE.sub(bare, line))
        out.append(line)
    return "\n".join(out)


def on_page_content(html, page, config, files):
    """На страницах персон, мест и фамилий вставляет под заголовком краткое меню разделов (H2)."""
    if not FILE_ID.match(posixpath.basename(page.file.src_uri)) or not page.file.src_uri.startswith(("people/", "places/", "surnames/")):
        return html
    items = [c for top in page.toc for c in top.children] if page.toc else []
    if len(items) < 2:
        return html
    links = "".join(f'<li><a href="{i.url}">{i.title}</a></li>' for i in items)
    menu = f'<nav class="page-menu" aria-label="Разделы страницы"><ul>{links}</ul></nav>'
    pos = html.find("</h1>")
    return html[: pos + 5] + menu + html[pos + 5 :] if pos != -1 else menu + html
