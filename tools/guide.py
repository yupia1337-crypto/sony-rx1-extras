"""Build the two offline, illustrated quick guides with standard Python."""
import html
import re

HOME = "https://github.com/yupia1337-crypto/sony-rx1-extras/blob/main/"


def inline(text):
    def link(match):
        image, title, ref = match.groups()
        if image:
            return f'<img alt="{title}" src="docs/{ref}">'
        if ref in ("use.md", "use.en.md"):
            ref = "Guide.html" if ref == "use.md" else "Guide.en.html"
        elif not ref.startswith("https://"):
            ref = HOME + (ref[3:] if ref.startswith("../") else "docs/" + ref)
        return f'<a href="{ref}">{title}</a>'
    s = re.sub(r'(!?)\[([^]]+)\]\(([^)]+)\)', link, html.escape(text))
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'\x60([^\x60]+)\x60', r'<code>\1</code>', s)


def build_guides(app):
    for suffix, language in (("", "zh-CN"), (".en", "en")):
        lines = (app / "docs" / ("use" + suffix + ".md")).read_text("utf8").splitlines()
        out = ['<!doctype html><html lang="'+language+'"><meta charset="utf-8">',
               '<title>'+html.escape(lines[0][2:])+'</title>',
               '<style>body{font:17px/1.65 "Segoe UI","Microsoft YaHei UI",sans-serif;'
               'max-width:870px;margin:3rem auto;padding:0 24px;color:#202731}img{width:100%}'
               'a{color:#155894}code{background:#eee;padding:2px 4px}h2{margin-top:38px}'
               'h1{border-bottom:4px solid #ff893e;padding-bottom:12px}'
               'td{vertical-align:top;border-bottom:1px solid #ddd;padding:10px}'
               'td:first-child{width:27%;font-weight:bold}table{border-collapse:collapse}</style><body>']
        table = False
        for line in lines:
            if line.startswith("|"):
                if not table:
                    out.append("<table>")
                    table = True
                if not line.startswith("| ---"):
                    out.append("<tr>"+"".join("<td>"+inline(cell.strip())+"</td>"
                               for cell in line.strip("|").split("|"))+"</tr>")
                continue
            if table:
                out.append("</table>")
                table = False
            if line:
                depth = len(line) - len(line.lstrip("#"))
                tag = f"h{depth}" if depth else "p"
                out.append(f"<{tag}>"+inline(line[depth:].strip())+f"</{tag}>")
        out.append("</body></html>")
        (app / ("Guide"+suffix+".html")).write_text("\n".join(out),encoding="utf8")
