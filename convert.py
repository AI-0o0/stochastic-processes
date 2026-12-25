#!/usr/bin/env python3
"""Convert Stochastic Processes LaTeX sources -> HTML sections for the website."""
import re, html, json, os

W = os.path.expanduser('~/workspace')
AR = re.compile(r'[\u0600-\u06FF]')

def esc(t): return html.escape(t, quote=False)

def brace(s, i):
    """s[i]=='{' -> (inner, index after '}')"""
    assert s[i] == '{'
    d, j = 0, i
    while j < len(s):
        if s[j] == '\\': j += 2; continue
        if s[j] == '{': d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0: return s[i+1:j], j+1
        j += 1
    return s[i+1:], len(s)

def env_end(s, i, env):
    """i just after \\begin{env}; return (inner, index after \\end{env})"""
    pat = re.compile(r'\\(begin|end)\{' + re.escape(env) + r'\}')
    d, pos = 1, i
    while True:
        m = pat.search(s, pos)
        if not m: return s[i:], len(s)
        if m.group(1) == 'begin': d += 1
        else:
            d -= 1
            if d == 0: return s[i:m.start()], m.end()
        pos = m.end()

# ---------- TikZ -> SVG ----------
GREEK = {'alpha':'α','beta':'β','gamma':'γ','pi':'π','lambda':'λ','mu':'μ','sigma':'σ','infty':'∞','to':'→','mid':'|','le':'≤','ge':'≥','ne':'≠','times':'×','cdot':'·','approx':'≈','sum':'Σ','emptyset':'∅','checkmark':'✓'}
def math_text(t):
    t = t.replace('$','').strip()
    t = re.sub(r'\\(alpha|beta|gamma|pi|lambda|mu|sigma|infty|to|mid|le|ge|ne|times|cdot|approx|sum|emptyset|checkmark)(?![a-zA-Z])', lambda m: GREEK[m.group(1)], t)
    t = re.sub(r'\\text\{([^}]*)\}', r'\1', t)
    t = re.sub(r'\\[a-zA-Z]+', '', t)
    t = t.replace('{','').replace('}','').replace('\\,',' ').replace('\\ ',' ')
    # subscripts -> tspan
    t = re.sub(r'_\(([^)]*)\)', r'<tspan class="sub">\1</tspan>', t)
    t = re.sub(r'_([A-Za-z0-9]+)', r'<tspan class="sub">\1</tspan>', t)
    t = re.sub(r'\^\(([^)]*)\)', r'<tspan class="sup">\1</tspan>', t)
    t = re.sub(r'\^([A-Za-z0-9*+-]+)', r'<tspan class="sup">\1</tspan>', t)
    return t

def tikz_svg(src):
    opts = ''
    m = re.match(r'\s*\[([^\]]*)\]', src)
    if m: opts = m.group(1); src = src[m.end():]
    nd = re.search(r'node distance=([\d.]+)cm', opts)
    dist = float(nd.group(1)) if nd else 3.2
    nodes = {}   # id -> dict(x,y,label,shape)
    order = []
    # \node[style] (id) at (x,y) {label};  / \node[style] (id) [right of=a] {label}; / \node[style] at (x,y) {label};
    for stmt in src.split(';'):
        stmt = stmt.strip()
        if not stmt.startswith('\\node'): continue
        rest = stmt[5:].strip()
        style = ''
        if rest.startswith('['):
            j = rest.find(']'); style = rest[1:j]; rest = rest[j+1:].strip()
        nid = None
        if rest.startswith('('):
            j = rest.find(')'); nid = rest[1:j].strip(); rest = rest[j+1:].strip()
        x = y = None
        ma = re.match(r'at\s*\(([\d.-]+)\s*,\s*([\d.-]+)\)', rest)
        if ma:
            x, y = float(ma.group(1)), float(ma.group(2)); rest = rest[ma.end():].strip()
        elif rest.startswith('['):
            j = rest.find(']'); rel = rest[1:j]; rest = rest[j+1:].strip()
            mr = re.match(r'(right|left|above|below)(?:\s*=\s*([\d.]+)cm)?\s+of\s*=\s*(\w+)', rel) or \
                 re.match(r'(right|left|above|below)\s+of\s*=\s*(\w+)', rel)
            if mr:
                g = mr.groups(); direction = g[0]; d = float(g[1]) if len(g) == 3 and g[1] else dist; ref = g[-1]
                if ref in nodes:
                    bx, by = nodes[ref]['x'], nodes[ref]['y']
                    x, y = {'right':(bx+d,by),'left':(bx-d,by),'above':(bx,by+d),'below':(bx,by-d)}[direction]
        if not rest.startswith('{'): continue
        label, _ = brace(rest, 0)
        if x is None: x, y = len(order)*dist, 0
        shape = 'rect' if ('tnode' in style or 'obs' in style or 'rectangle' in style) else ('circle' if 'state' in style else 'text')
        key = nid or f'_t{len(order)}'
        nodes[key] = dict(x=x, y=y, label=label, shape=shape)
        order.append(key)
    edges = []
    for stmt in src.split(';'):
        stmt = stmt.strip()
        if not stmt.startswith('\\draw'): continue
        ids = re.findall(r'\((\w+)(?:\.(?:east|west|north|south))?\)', stmt)
        # drop coordinate pairs like (0,0)
        ids = [i for i in ids if i in nodes]
        if len(ids) < 1: continue
        lab = ''
        ml = re.search(r'node(?:\[[^\]]*\])?\s*\{', stmt)
        if ml:
            lab, _ = brace(stmt, ml.end()-1)
        bend = 0
        mb = re.search(r'bend (left|right)(?:=(\d+))?', stmt)
        if mb: bend = (int(mb.group(2) or 25)) * (1 if mb.group(1) == 'left' else -1)
        loop = 'loop' in stmt
        edges.append((ids[0], ids[-1], lab, bend, loop))
    if not nodes: return ''
    S = 92.0
    xs = [n['x'] for n in nodes.values()]; ys = [n['y'] for n in nodes.values()]
    pad = 0.85
    minx, maxx, miny, maxy = min(xs)-pad, max(xs)+pad, min(ys)-pad, max(ys)+pad
    Wd, Ht = (maxx-minx)*S, (maxy-miny)*S
    def px(n): return ((n['x']-minx)*S, (maxy-n['y'])*S)
    uid = 'a' + str(abs(hash(src)) % 99999)
    out = [f'<div class="diagram" dir="ltr"><svg viewBox="0 0 {Wd:.0f} {Ht:.0f}" role="img" aria-label="diagram">'
           f'<defs><marker id="{uid}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="arr-head"/></marker></defs>']
    for a, b, lab, bend, loop in edges:
        if a not in nodes or b not in nodes: continue
        x1, y1 = px(nodes[a]); x2, y2 = px(nodes[b])
        if loop or a == b:
            r = 30
            out.append(f'<path d="M {x1-16:.0f} {y1-26:.0f} C {x1-34:.0f} {y1-72:.0f}, {x1+34:.0f} {y1-72:.0f}, {x1+16:.0f} {y1-26:.0f}" class="edge" marker-end="url(#{uid})"/>')
            lx, ly = x1, y1-78
        elif bend:
            mx, my = (x1+x2)/2, (y1+y2)/2
            dx, dy = x2-x1, y2-y1; L = max((dx*dx+dy*dy)**.5, 1)
            k = bend/25*0.34*L
            cx, cy = mx - dy/L*k, my + dx/L*k   # bend left in tikz coords (y up) -> flip sign for svg
            # shorten ends toward node borders
            out.append(f'<path d="M {x1:.0f} {y1:.0f} Q {cx:.0f} {cy:.0f} {x2:.0f} {y2:.0f}" class="edge" marker-end="url(#{uid})"/>')
            lx, ly = (x1+2*cx+x2)/4, (y1+2*cy+y2)/4 - 8
        else:
            # trim to node edge approx
            dx, dy = x2-x1, y2-y1; L = max((dx*dx+dy*dy)**.5, 1)
            trim1 = 78 if nodes[a]['shape'] == 'rect' else 34
            trim2 = 82 if nodes[b]['shape'] == 'rect' else 38
            if L > trim1+trim2+10:
                x1, y1 = x1+dx/L*trim1, y1+dy/L*trim1
                x2, y2 = x2-dx/L*trim2, y2-dy/L*trim2
            out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" class="edge" marker-end="url(#{uid})"/>')
            lx, ly = (x1+x2)/2, (y1+y2)/2 - 8
        if lab.strip():
            out.append(f'<text x="{lx:.0f}" y="{ly:.0f}" class="edge-lab">{math_text(lab)}</text>')
    for k in order:
        n = nodes[k]; x, y = px(n)
        lines = [math_text(p) for p in re.split(r'\\\\', n['label']) if p.strip()]
        if n['shape'] == 'circle':
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="38" class="node-c"/>')
            out.append(f'<text x="{x:.0f}" y="{y+6:.0f}" class="node-lab big">{lines[0] if lines else ""}</text>')
        elif n['shape'] == 'rect':
            w = 152
            out.append(f'<rect x="{x-w/2:.0f}" y="{y-30:.0f}" width="{w}" height="60" rx="14" class="node-r"/>')
            if len(lines) >= 2:
                out.append(f'<text x="{x:.0f}" y="{y-4:.0f}" class="node-lab big">{lines[0]}</text>')
                out.append(f'<text x="{x:.0f}" y="{y+19:.0f}" class="node-lab val">{lines[1]}</text>')
            elif lines:
                out.append(f'<text x="{x:.0f}" y="{y+6:.0f}" class="node-lab big">{lines[0]}</text>')
        else:
            out.append(f'<text x="{x:.0f}" y="{y+5:.0f}" class="node-lab head">{" ".join(lines)}</text>')
    out.append('</svg></div>')
    return ''.join(out)

# ---------- main parser ----------
STRIP_CMDS = {'vspace','hspace','color','definecolor','pagestyle','setlength','rule','fontsize'}
FONT_CMDS = {'small','large','Large','LARGE','huge','Huge','normalsize','footnotesize','scriptsize','tiny','bfseries','itshape','selectfont','noindent','centering','raggedright','em','bf','it','rm','sf','tt','color'}

def dir_of(text):
    ar = len(AR.findall(text)); en = len(re.findall(r'[A-Za-z]', text))
    return 'rtl' if ar > 0 and ar >= en*0.35 else 'ltr'

class Parser:
    def __init__(self, sol_label='الحل وشرح الحل'):
        self.sol_label = sol_label
        self.sec_count = 0

    def parse(self, s):
        """returns list of block HTML strings"""
        blocks, buf = [], []
        def flush():
            t = ''.join(buf).strip()
            buf.clear()
            if t:
                d = dir_of(re.sub(r'<[^>]+>', '', t))
                blocks.append(f'<p dir="{d}" class="{"ar" if d=="rtl" else "en"}">{t}</p>')
        i, n = 0, len(s)
        while i < n:
            c = s[i]
            if s.startswith('\n\n', i) or re.match(r'\n\s*\n', s[i:i+8] or ''):
                m = re.match(r'\n\s*\n', s[i:]); flush(); i += m.end(); continue
            if c == '\\':
                m = re.match(r'\\begin\{([a-zA-Z*]+)\}', s[i:])
                if m:
                    env = m.group(1); inner, j = env_end(s, i+m.end(), env)
                    flush(); blocks.extend(self.env(env, inner)); i = j; continue
                if s.startswith('\\[', i):
                    j = s.find('\\]', i)
                    if j < 0: j = n
                    flush(); blocks.append(self.display(s[i+2:j])); i = j+2; continue
                m = re.match(r'\\(secn|QQ)\b', s[i:])
                if m:
                    flush(); html_, i = self.macro(s, i, m.group(1)); blocks.extend(html_); continue
                m = re.match(r'\\(textbf|emph|textit|textenglish|text|mathrm|underline)\s*\{', s[i:])
                if m:
                    inner, j = brace(s, i+m.end()-1)
                    inner_html = self.inline(inner)
                    cmd = m.group(1)
                    if cmd == 'textbf': buf.append(f'<b>{inner_html}</b>')
                    elif cmd in ('emph','textit'): buf.append(f'<em>{inner_html}</em>')
                    elif cmd == 'textenglish': buf.append(f'\u200f<span class="en-term" dir="ltr">{inner_html}</span>\u200f')
                    else: buf.append(inner_html)
                    i = j; continue
                m = re.match(r'\\([a-zA-Z]+)\*?', s[i:])
                if m:
                    cmd = m.group(1); j = i + m.end()
                    if cmd in ('par',):
                        flush(); i = j; continue
                    if cmd in ('newpage','clearpage','bigskip','medskip','smallskip','hfill','vfill'):
                        flush(); i = j; continue
                    if cmd == 'textbullet': buf.append('•'); i = j; continue
                    if cmd == 'checkmark': buf.append('✓'); i = j; continue
                    if cmd == 'blacksquare': buf.append('■'); i = j; continue
                    if cmd == 'dots' or cmd == 'ldots': buf.append('…'); i = j; continue
                    if cmd in STRIP_CMDS:
                        # swallow following {...} args (up to 2) and [..]
                        for _ in range(2):
                            jj = j
                            while jj < n and s[jj] in ' \t': jj += 1
                            if jj < n and s[jj] == '{': _, j = brace(s, jj)
                            elif jj < n and s[jj] == '[':
                                k = s.find(']', jj); j = k+1 if k >= 0 else jj
                            else: break
                        i = j; continue
                    if cmd in FONT_CMDS:
                        if cmd == 'color':
                            jj = j
                            while jj < n and s[jj] in ' \t': jj += 1
                            if jj < n and s[jj] == '{': _, j = brace(s, jj)
                        i = j; continue
                    # unknown command: keep as inline math-ish text if it has brace arg
                    jj = j
                    while jj < n and s[jj] in ' \t': jj += 1
                    if jj < n and s[jj] == '{':
                        inner, j2 = brace(s, jj); buf.append(self.inline(inner)); i = j2; continue
                    i = j; continue
                # escaped char / line break
                if s.startswith('\\\\', i):
                    j = i+2
                    if j < n and s[j] == '[':
                        k = s.find(']', j); j = k+1 if k >= 0 else j
                    buf.append('<br>'); i = j; continue
                m = re.match(r'\\(.)', s[i:], re.S)
                if m:
                    buf.append(esc(m.group(1))); i += 2; continue
                i += 1; continue
            if c == '$':
                j = s.find('$', i+1)
                if j < 0: j = n
                buf.append('\\(' + esc(s[i+1:j].strip()) + '\\)'); i = j+1; continue
            if c == '{':
                inner, j = brace(s, i)
                buf.append(self.inline(inner)); i = j; continue
            if c == '}':
                i += 1; continue
            if c == '~':
                buf.append(' '); i += 1; continue
            if c == '%':
                j = s.find('\n', i); i = j if j >= 0 else n; continue
            # plain run
            m = re.match(r'[^\\${}%~\n]+', s[i:])
            if m:
                t = m.group(0)
                t = t.replace('---', '—').replace('--', '–').replace('``', '«').replace("''", '»')
                buf.append(esc(t)); i += m.end(); continue
            buf.append(' '); i += 1
        flush()
        return [b for b in blocks if b.strip()]

    def inline(self, s):
        blocks = self.parse(s)
        parts = []
        for b in blocks:
            m = re.match(r'<p[^>]*>(.*)</p>$', b, re.S)
            parts.append(m.group(1) if m else b)
        return ' '.join(parts)

    def display(self, tex):
        tex = tex.strip()
        return f'<div class="math" dir="ltr">\\[{esc(tex)}\\]</div>'

    def macro(self, s, i, name):
        j = i + len(name) + 1
        args = []
        need = 2 if name == 'secn' else 4
        while len(args) < need:
            while j < len(s) and s[j] in ' \t\n': j += 1
            if j < len(s) and s[j] == '{':
                a, j = brace(s, j); args.append(a)
            else:
                args.append(''); break
        if name == 'secn':
            self.sec_count += 1
            title = self.inline(args[0]); sub = self.inline(args[1]) if len(args) > 1 else ''
            sub_html = f'<span class="sec-sub" dir="ltr">{sub}</span>' if sub.strip() else ''
            return [f'<h2 class="sec" dir="ltr" id="SECID-{self.sec_count}"><span class="dot"></span>{title}{sub_html}</h2>'], j
        # QQ: num, question, solution, arabic explanation
        num, q, sol, ar = args
        prob = [f'<article class="prob" data-q="Question {esc(num.strip())}">',
                f'<p dir="ltr" class="en prob-q"><b>Question {esc(num.strip())}.</b> {self.inline(q)}</p>',
                f'<details class="sol"><summary>{self.sol_label}</summary><div class="sol-body">']
        prob.append(f'<p dir="ltr" class="en"><b>Solution.</b> {self.inline(sol)}</p>')
        if ar.strip():
            prob.append(f'<div class="sharh" dir="rtl"><p class="ar"><b>شرح الحل:</b> {self.inline(ar)}</p></div>')
        prob.append('</div></details></article>')
        return [''.join(prob)], j

    def env(self, env, inner):
        if env == 'tikzpicture':
            svg = tikz_svg(inner)
            return [svg] if svg else []
        if env in ('align*', 'align', 'equation*', 'gather*'):
            return [self.display('\\begin{aligned}' + inner.strip() + '\\end{aligned}')]
        if env == 'tabular':
            return [self.tabular(inner)]
        if env == 'Arabic':
            blocks = self.parse(inner)
            blocks = [re.sub(r'<p dir="ltr" class="en">', '<p dir="rtl" class="ar">', b) for b in blocks]
            return [f'<div class="ar-block" dir="rtl">{"".join(blocks)}</div>']
        if env == 'formula':
            blocks = self.parse(inner)
            d = dir_of(re.sub(r'<[^>]+>', '', ''.join(blocks)))
            return [f'<div class="formula" dir="{d}">{"".join(blocks)}</div>']
        if env == 'solution':
            blocks = self.parse(inner)
            # wrap trailing Arabic شرح blocks in sharh styling
            blocks = [b.replace('class="ar-block"', 'class="ar-block sharh"') for b in blocks]
            return [f'<details class="sol"><summary>{self.sol_label}</summary><div class="sol-body">{"".join(blocks)}</div></details>']
        if env == 'center':
            blocks = self.parse(inner)
            return [f'<div class="center">{"".join(blocks)}</div>']
        if env in ('itemize', 'enumerate'):
            items = re.split(r'\\item\b', inner)[1:]
            lis = ''.join(f'<li>{self.inline(it)}</li>' for it in items)
            return [f'<ul class="dots">{lis}</ul>']
        if env == 'document':
            return self.parse(inner)
        # pmatrix etc. outside math: treat as display
        if env in ('pmatrix','bmatrix','vmatrix','array','smallmatrix','cases'):
            return [self.display(f'\\begin{{{env}}}{inner}\\end{{{env}}}')]
        return self.parse(inner)

    def tabular(self, inner):
        inner = re.sub(r'^\s*\{[^}]*\}', '', inner)
        rows = []
        for row in re.split(r'\\\\', inner):
            row = row.replace('\\hline', '').strip()
            if not row: continue
            cells = [self.inline(c.strip()) for c in row.split('&')]
            rows.append('<tr>' + ''.join(f'<td>{c}</td>' for c in cells) + '</tr>')
        return f'<div class="tbl-wrap" dir="ltr"><table class="tbl">{"".join(rows)}</table></div>'

# ---------- section assembly ----------
def extract_cover(body):
    """remove first center env (cover); return (title_en, subtitle, intro_html, rest)"""
    m = re.search(r'\\begin\{center\}', body)
    if not m: return '', '', '', body
    inner, j = env_end(body, m.end(), 'center')
    title = ''
    mt = re.search(r'\\fontsize\{\d+\}\{\d+\}\\selectfont\\bfseries\s*(.*?)(?:\\par|\})', inner, re.S)
    if mt: title = re.sub(r'\s+', ' ', mt.group(1).replace('\\\\', ' ')).strip()
    sub = ''
    ms = re.search(r'\{\\Large\s*(.*?)\}', inner, re.S)
    if ms: sub = re.sub(r'\s+', ' ', ms.group(1).replace('\\\\', ' ')).strip()
    intro = ''
    mf = re.search(r'\\begin\{formula\}', inner)
    if mf:
        finner, _ = env_end(inner, mf.end(), 'formula')
        intro = Parser().parse(finner)
        intro = ''.join(intro)
    rest = body[j:]
    rest = re.sub(r'^\s*\\newpage', '', rest)
    return title, sub, intro, rest

def wrap_problems(blocks):
    """group Problem statement + following solution/details into article.prob"""
    out, cur = [], None
    def close():
        nonlocal cur
        if cur is not None:
            out.append('<article class="prob">' + ''.join(cur) + '</article>'); cur = None
    for b in blocks:
        is_prob = bool(re.match(r'<p[^>]*><b>(Problem|Question)\s', b))
        is_sec = b.startswith('<h2')
        is_checklist = b.startswith('<div class="formula"') and 'قائمة الامتحان' in b
        if is_prob:
            close(); cur = [b.replace('class="en"', 'class="en prob-q"', 1) if 'prob-q' not in b else b]
        elif is_sec or is_checklist:
            close(); out.append(b)
        elif cur is not None:
            cur.append(b)
            # a problem ends after its solution details; next stray block starts fresh
            if b.startswith('<details class="sol"'):
                close()
        else:
            out.append(b)
    close()
    return out

SECTIONS = [
    # id, badge, symbol, arabic title, file, sol label
    ('lec1', '1', 'X<sub>t</sub>', 'مقدمة العمليات العشوائية', 'stochastic-lec01/lec01-explained.tex', 'الحل وشرح الحل'),
    ('lec2', '2', 'P<sup>n</sup>', 'التوزيع الابتدائي والانتقالات متعددة الخطوات', 'stochastic-lec02/lec02-explained.tex', 'الحل وشرح الحل'),
    ('lec3', '3', 'πP = π', 'التوزيع الثابت وحالة الاستقرار', 'stochastic-lec03/lec03-explained.tex', 'الحل وشرح الحل'),
    ('lec4', '4', 'f<sub>ii</sub>', 'لعبة المقامر وتصنيف الحالات', 'stochastic-lec04/lec04-explained.tex', 'الحل وشرح الحل'),
    ('lec5', '5', 'u<sub>i</sub>', 'لعبة المقامر وحساب الاحتمالات', 'stochastic-lec05/lec05-explained.tex', 'الحل وشرح الحل'),
    ('lec6', '6', 'N = (I−Q)<sup>−1</sup>', 'عدد الزيارات المتوقع والامتصاص', 'stochastic-lec06/lec06-explained.tex', 'الحل وشرح الحل'),
    ('lec7', '7', 'E[T]', 'تحليل الخطوة الأولى', 'stochastic-lec07/lec07-explained.tex', 'الحل وشرح الحل'),
    ('lec8', '8', 'α<sub>t</sub>', 'نموذج ماركوف المخفي وخوارزمية Forward', 'stochastic-lec08/lec08-explained.tex', 'الحل وشرح الحل'),
    ('lec9', '9', 'β<sub>t</sub>', 'خوارزمية Backward', 'stochastic-lec09/lec09-explained.tex', 'الحل وشرح الحل'),
    ('ctmc', '10–11', 'P(t) = e<sup>Qt</sup>', 'سلاسل ماركوف مستمرة الوقت CTMC', 'stochastic-ctmc/ctmc-explained.tex', 'الحل وشرح الحل'),
    ('proofs', '✓', 'Q.E.D.', 'البراهين Proofs', 'stochastic-proofs/proofs-explained.tex', 'شرح الـ Proof بالعربي'),
    ('sheet', '90', '؟', 'شيت الأسئلة المجمع', 'stochastic-sheet/sheet.tex', 'الحل وشرح الحل'),
    ('bank', '★', '؟؟', 'بنك الأسئلة والامتحانات التجريبية', 'stochastic-bank/bank.tex', 'الحل وشرح الحل'),
]

def build():
    sections = []
    for sid, badge, symbol, ar_title, path, sol_label in SECTIONS:
        src = open(os.path.join(W, path)).read()
        body = src.split('\\begin{document}', 1)[1].rsplit('\\end{document}', 1)[0]
        title, sub, intro, rest = extract_cover(body)
        p = Parser(sol_label=sol_label)
        blocks = wrap_problems(p.parse(rest))
        html_body = ''.join(blocks)
        # unique sec ids
        counter = [0]
        def repl(m):
            counter[0] += 1
            return f'id="{sid}-s{counter[0]}"'
        html_body = re.sub(r'id="SECID-\d+"', repl, html_body)
        n_prob = html_body.count('class="prob"')
        n_sol = html_body.count('<details class="sol"')
        secs = re.findall(r'<h2 class="sec" dir="ltr" id="([^"]+)"><span class="dot"></span>(.*?)<', html_body)
        sections.append(dict(id=sid, badge=badge, symbol=symbol, ar=ar_title, en=title, sub=sub,
                             intro=intro, body=html_body, n_prob=n_prob, n_sol=n_sol, secs=secs))
        print(sid, '|', title, '| problems:', n_prob, '| solutions:', n_sol, '| html KB:', len(html_body)//1024)
    return sections

if __name__ == '__main__':
    secs = build()
    json.dump(secs, open(os.path.join(W, 'stochastic-site/sections.json'), 'w'), ensure_ascii=False)
    print('total problems', sum(s['n_prob'] for s in secs))
