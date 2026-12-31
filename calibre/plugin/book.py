"""The chapters of a book in reading order, as (title, text)."""
import os
import re
import shutil

FORMATS = ("EPUB", "KEPUB", "AZW3", "MOBI", "DOCX", "FB2", "HTMLZ", "ODT", "RTF", "LIT", "PRC", "AZW", "TXT", "TXTZ", "HTML", "PDF")
BLOCKS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "br", "tr", "blockquote", "dt", "dd", "section", "pre", "hr", "figcaption", "td", "th"}
SILENT = {"script", "style", "head", "svg", "math", "audio", "video", "rt", "rp"}


def tidy(text):
    """A heading without a full stop still ends: give it one, so that the voice pauses."""
    out = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if re.search(r"\w", line):
            out.append(line if re.search(r"""[.!?:;,…]["'”’)\]]*$""", line) else line + ".")
    return "\n".join(out)


def plain(root):
    parts = []

    def walk(el):
        tag = el.tag.rpartition("}")[2].lower() if isinstance(el.tag, str) else None
        if tag and tag not in SILENT and el.get("aria-hidden") != "true":
            if tag in BLOCKS:
                parts.append("\n")
            parts.append((el.text or "").replace("\n", " "))
            for child in el:
                walk(child)
                parts.append((child.tail or "").replace("\n", " "))
            if tag in BLOCKS:
                parts.append("\n")

    walk(root)
    return tidy("".join(parts))


def chapters(path, work):
    """PATH may be any format that calibre can convert. WORK is an empty folder."""
    from calibre.ebooks.oeb.polish.container import get_container
    from calibre.ebooks.oeb.polish.toc import get_toc

    if not path.lower().endswith((".epub", ".kepub", ".azw3")):
        from calibre.utils.ipc.simple_worker import fork_job

        epub = os.path.join(work, "book.epub")
        fork_job("calibre.ebooks.conversion.cli", "main", (["ebook-convert", path, epub],), no_output=True, timeout=1800)
        if not os.path.exists(epub):
            raise ValueError("calibre could not convert this book.")
        path = epub
    copy = os.path.join(work, "copy" + os.path.splitext(path)[1])
    shutil.copy2(path, copy)
    book = get_container(copy, tweak_mode=True)
    titles = {}
    for entry in get_toc(book).iterdescendants():
        if entry.dest and entry.title:
            titles.setdefault(entry.dest, entry.title)
    found = []
    for name, _linear in book.spine_names:  # The order the book is read in, not the order of the file names.
        root = book.parsed(name)
        if not hasattr(root, "xpath"):
            continue
        body = root.xpath('//*[local-name()="body"]')
        text = plain(body[0]) if body else ""
        if not text:
            continue
        head = root.xpath('//*[local-name()="h1" or local-name()="h2"]')
        title = titles.get(name) or (" ".join("".join(head[0].itertext()).split()) if head else "")
        # A long chapter is often cut into files. A part that no contents entry points to belongs to the one before.
        if found and titles and name not in titles:
            found[-1][1] += "\n" + text
        else:
            found.append([title or f"Part {len(found) + 1}", text])
    return [tuple(c) for c in found]
