#!/usr/bin/env python3
"""Find WCAG failures that can be proven from source code: HTML, JSX, TSX, Astro and CSS.

Usage: python3 wcag.py [--json] PATH [PATH ...]     (files or folders)

Two kinds of finding: "failure" is proven by the code shown; "check" needs a person or a browser to decide.
Exit code: 0 no failures found, 1 failures found, 2 nothing was checked or a named path could not be read.
Finding nothing is not a pass: most criteria cannot be judged from source. Standard library only.
"""
import argparse
import colorsys
import json
import os
import re
import sys

# Criteria this checker reports: name, level, and whether it is new in WCAG 2.2.
CRITERIA = {
    "1.1.1": ("Non-text Content", "A", False),
    "1.4.3": ("Contrast (Minimum)", "AA", False),
    "1.4.4": ("Resize Text", "AA", False),
    "2.1.1": ("Keyboard", "A", False),
    "2.4.2": ("Page Titled", "A", False),
    "2.4.3": ("Focus Order", "A", False),
    "2.4.7": ("Focus Visible", "AA", False),
    "2.5.7": ("Dragging Movements", "AA", True),
    "3.1.1": ("Language of Page", "A", False),
    "3.3.2": ("Labels or Instructions", "A", False),
    "4.1.2": ("Name, Role, Value", "A", False),
}
MARKUP = {".html": "html", ".htm": "html", ".jsx": "jsx", ".tsx": "jsx", ".astro": "astro"}
SUPPORTED = set(MARKUP) | {".css"}
# Interface files the checker cannot read. In a folder they are named one by one; anything else is only counted.
UNSUPPORTED = {".vue", ".svelte", ".js", ".mjs", ".ts", ".scss", ".sass", ".less", ".styl", ".mdx", ".php", ".erb",
               ".hbs", ".ejs", ".pug", ".njk", ".liquid", ".twig", ".svg"}
IGNORED_DIRS = {"node_modules", ".git", "dist", "build", "out", "coverage", ".next", ".astro", ".cache", "vendor"}

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
IMPLIED_END = {"li", "p", "td", "th", "tr", "option", "dt", "dd"}
NATIVE_CONTROLS = {"button", "input", "select", "textarea", "summary", "option", "label", "details", "audio", "video",
                   "iframe", "form", "body", "html", "dialog"}
ICON = re.compile(r"Icon|Svg|SVG|Glyph")
STRING = re.compile(r"""\s*(?:'([^'\\]*)'|"([^"\\]*)"|`((?:[^`\\$]|\$(?!\{))*)`)\s*""")  # a literal with nothing filled in
NUMBER = r"\d*\.?\d+"
RENDERS_NOTHING = {"", "false", "true", "null", "undefined"}
TAG = re.compile(r"<([A-Za-z][\w.:-]*)?(?=[\s/>])")


class Expr:
    """A {...} expression: its source text and the elements written inside it."""

    def __init__(self, parent):
        self.parent, self.kids, self.text = parent, [], ""


class El:
    def __init__(self, tag, line, parent):
        self.tag, self.line, self.parent = tag, line, parent
        self.attrs, self.kids, self.spread, self.source = {}, [], False, ""

    def get(self, *names):
        """The first of these attributes that is present: a string, True (no value) or an Expr."""
        for name in names:
            if name in self.attrs:
                return self.attrs[name]
        return None

    def filled(self, *names):
        """True when one of these attributes has a value that is not blank."""
        return any(isinstance(v, Expr) or (isinstance(v, str) and v.strip())
                   for v in (self.attrs.get(n) for n in names))

    @property
    def custom(self):
        return self.tag[:1].isupper() or "." in self.tag or "-" in self.tag


class Unreadable(Exception):
    pass


class Markup:
    """A forgiving reader for whole tags. It keeps going past broken markup and says where it had to stop."""

    def __init__(self, source, dialect):
        self.s, self.dialect, self.i = source, dialect, 0
        self.elements, self.styles, self.unread_styles, self.stopped = [], [], [], None
        self.root = El("", 1, None)
        try:
            if dialect == "jsx":
                self.code(self.root, None)
            else:
                while self.i < len(source):
                    self.children(self.root)
        except (Unreadable, RecursionError):
            self.stopped = self.line(min(self.i, len(source)))

    def line(self, at):
        return self.s.count("\n", 0, at) + 1

    def skip_to(self, text, start):
        at = self.s.find(text, start)
        if at < 0:
            self.i = start
            raise Unreadable
        self.i = at + len(text)

    def children(self, parent):
        s = self.s
        while self.i < len(s):
            if s.startswith("<!--", self.i) and self.dialect != "jsx":
                self.skip_to("-->", self.i)
            elif s.startswith("</", self.i):
                end = s.find(">", self.i)
                if end < 0:
                    raise Unreadable
                name = s[self.i + 2:end].strip()
                if self.same(name, parent.tag):
                    self.i = end + 1
                    return
                up = parent.parent
                while isinstance(up, El) and not self.same(name, up.tag):
                    up = up.parent
                if isinstance(up, El) and up is not self.root:
                    return  # the parent was never closed; let its ancestor take this end tag
                self.i = end + 1
            elif s[self.i] == "<" and TAG.match(s, self.i):
                name = TAG.match(s, self.i)[1] or ""
                if self.dialect != "jsx" and name.lower() in IMPLIED_END and self.same(name, parent.tag):
                    return
                self.element(parent)
            elif s.startswith("<!", self.i):
                self.skip_to(">", self.i)
            elif s[self.i] == "{" and self.dialect != "html":
                expr = Expr(parent)
                self.i += 1
                expr.text = self.code(expr, "}")
                parent.kids.append(expr)
            else:
                stop = re.compile(r"[<{]" if self.dialect != "html" else "<").search(s, self.i + 1)
                end = stop.start() if stop else len(s)
                parent.kids.append(s[self.i:end])
                self.i = end

    def same(self, a, b):
        return a.lower() == b.lower() if self.dialect == "html" else a == b

    def element(self, parent):
        s, start = self.s, self.i
        match = TAG.match(s, start)
        name = match[1] or ""
        el = El(name.lower() if self.dialect == "html" else name, self.line(start), parent)
        self.i = match.end()
        closed = self.attributes(el)
        el.source = re.sub(r"\s+", " ", s[start:self.i])
        parent.kids.append(el)
        self.elements.append(el)
        if closed or (self.dialect != "jsx" and el.tag in VOID):
            return
        if self.dialect != "jsx" and el.tag in ("script", "style", "textarea", "title"):
            end = re.compile(r"</" + el.tag + r"\s*>", re.I).search(s, self.i)
            if not end:
                raise Unreadable
            if el.tag == "style":
                self.styles.append((el, s[self.i:end.start()], self.line(self.i)))
            elif el.tag == "title":
                el.kids.append(s[self.i:end.start()])
            self.i = end.end()
            return
        start = self.i
        self.children(el)
        if el.tag == "style":
            self.script_style(el, start)

    def script_style(self, el, start):
        """The CSS of <style>{`...`}</style>, when it is one plain string."""
        parts = [k for k in el.kids if not isinstance(k, str) or k.strip()]
        literal = STRING.fullmatch(parts[0].text) if len(parts) == 1 and isinstance(parts[0], Expr) else None
        css = next((g for g in literal.groups() if g is not None), "") if literal else None
        if css is None:
            self.unread_styles.append(el.line)
        elif css:
            self.styles.append((el, css, self.line(self.s.find(css, start))))

    def attributes(self, el):
        """Read up to the end of the tag. True when the tag closes itself."""
        s = self.s
        while self.i < len(s):
            c = s[self.i]
            if c.isspace():
                self.i += 1
            elif c == ">":
                self.i += 1
                return False
            elif s.startswith("/>", self.i):
                self.i += 2
                return self.dialect != "html"
            elif self.dialect == "jsx" and s.startswith("/*", self.i):
                self.skip_to("*/", self.i)
            elif self.dialect == "jsx" and s.startswith("//", self.i):
                self.skip_to("\n", self.i)
            elif c == "{" and self.dialect != "html":
                expr = Expr(el)
                self.i += 1
                expr.text = self.code(expr, "}")
                text = expr.text.strip()
                if text.startswith("..."):
                    el.spread = True
                elif re.fullmatch(r"[\w$]+", text):
                    el.attrs[text.lower()] = expr  # Astro shorthand: {alt}
            else:
                name = re.compile(r"[^\s=/>{}\"'<]+").match(s, self.i)
                if not name:
                    self.i += 1
                    continue
                self.i = name.end()
                key = {"htmlfor": "for"}.get(name[0].lower(), name[0].lower())
                equals = re.compile(r"\s*=\s*").match(s, self.i)
                value = True
                if equals:
                    self.i = equals.end()
                    value = self.value(el)
                if isinstance(value, Expr) and value.text.strip() == "false":
                    if not key.startswith("aria-"):
                        continue  # {false} leaves the attribute out
                    value = "false"
                el.attrs.setdefault(key, value)
        raise Unreadable

    def value(self, el):
        s, c = self.s, self.s[self.i:self.i + 1]
        if c in ("'", '"') and c:
            start = self.i + 1
            self.skip_to(c, start)
            return s[start:self.i - 1]
        if self.dialect != "html" and c in ("{", "`") and c:
            expr = Expr(el)
            if c == "{":
                self.i += 1
                expr.text = self.code(expr, "}")
            else:
                start = self.i
                self.template()
                expr.text = s[start:self.i]
            literal = STRING.fullmatch(expr.text)
            if literal:
                return next(g for g in literal.groups() if g is not None)
            return True if expr.text.strip() == "true" else expr
        bare = re.compile(r"[^\s>]*").match(s, self.i)
        self.i = bare.end()
        return bare[0]

    def template(self):
        self.i += 1
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == "\\":
                self.i += 2
            elif c == "`":
                self.i += 1
                return
            elif self.s.startswith("${", self.i):
                self.i += 2
                self.code(Expr(None), "}")
            else:
                self.i += 1
        raise Unreadable

    def code(self, parent, end):
        """Read script source up to its closing brace, collecting the elements in it."""
        s, start, depth = self.s, self.i, 0
        code_end = start  # where the last real code ended, so comments and spaces do not count as what came before
        while self.i < len(s):
            c = s[self.i]
            if c.isspace():
                self.i += 1
                continue
            if s.startswith("//", self.i):
                at = s.find("\n", self.i)
                self.i = len(s) if at < 0 else at
                continue
            if s.startswith("/*", self.i):
                self.skip_to("*/", self.i)
                continue
            if s.startswith("<!--", self.i) and self.dialect == "astro":
                self.skip_to("-->", self.i)
                continue
            if c in "'\"":
                literal = re.compile(c + r"(?:\\.|[^\\\n" + c + r"])*" + c + "?", re.S).match(s, self.i)
                self.i = literal.end()
            elif c == "`":
                self.template()
            elif c == "/" and self.starts_value(start, code_end):
                pattern = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/").match(s, self.i)
                self.i = pattern.end() if pattern else self.i + 1
            elif c == "<" and TAG.match(s, self.i) and self.starts_value(start, code_end) \
                    and not re.compile(r"<\w+\s+extends\b").match(s, self.i):
                self.element(parent)
            elif c == "}":
                self.i += 1
                if depth == 0 and end:
                    return s[start:self.i - 1]
                depth = max(0, depth - 1)
            else:
                depth += c == "{"
                self.i += 1
            code_end = self.i
        if end:
            raise Unreadable
        return s[start:]

    def starts_value(self, start, code_end):
        """Whether an expression can begin here, so "<" is a tag and "/" a pattern, not an operator."""
        before = self.s[max(start, code_end - 200):code_end]
        if not before:
            return True
        word = re.search(r"[\w$]+$", before)
        if word:
            return word[0] in ("return", "default", "case", "yield", "await", "else", "typeof")
        return before[-1] not in ")]'\"`" if before[-1] != ">" or before.endswith("=>") else self.s[self.i] == "<"


# --- names ---------------------------------------------------------------------------------------------------------

def is_true(value):
    return value is True or (isinstance(value, str) and value.strip().lower() == "true")


def inside(el, test):
    """Whether this element or one around it passes the test."""
    while el is not None:
        if isinstance(el, El) and test(el):
            return True
        el = el.parent
    return False


def removed(el):
    """Hidden from everyone, for certain. A value decided at run time does not count: the content shows in some states."""
    return any(v is True or (isinstance(v, str) and v != "until-found") for v in (el.get("hidden"), el.get("inert")))


def takes_focus(el):
    """'yes', 'no', or 'maybe' when it is decided at run time."""
    tabindex, disabled = el.get("tabindex"), el.get("disabled")
    order = tabindex.text if isinstance(tabindex, Expr) else tabindex
    number = re.fullmatch(r"\s*(-?)\d+\s*", order) if isinstance(order, str) else None
    native = el.tag in ("button", "select", "textarea") or (el.tag == "a" and el.get("href") is not None) \
        or (el.tag == "input" and el.get("type") != "hidden")
    if (number and number[1]) or (native and disabled is not None and not isinstance(disabled, Expr)):
        return "no"
    if not native and tabindex is None:
        return "no"
    unsure = isinstance(disabled, Expr) or (tabindex is not None and not number) or el.spread
    return "maybe" if unsure else "yes"


def name_of(node):
    """'yes' has a name, 'no' has none, 'maybe' when it depends on code in another file."""
    if isinstance(node, str):
        return "yes" if node.strip() else "no"
    if isinstance(node, Expr):
        if not node.kids:
            code = re.sub(r"/\*.*?\*/|//[^\n]*", "", node.text, flags=re.S).strip()
            literal = STRING.fullmatch(code)
            blank = not any((g or "").strip() for g in literal.groups()) if literal else code in RENDERS_NOTHING
            return "no" if blank else "yes"
        return "yes" if any(name_of(k) == "yes" for k in node.kids) else "maybe"
    if is_true(node.get("aria-hidden")):
        return "no"
    if node.filled("aria-label", "aria-labelledby", "title"):
        return "yes"
    if node.tag in ("img", "area"):
        return "yes" if node.filled("alt") else "maybe" if node.spread else "no"
    if node.get("dangerouslysetinnerhtml", "set:html", "set:text") is not None or node.tag == "slot":
        return "maybe"
    if node.custom and node.filled("label", "alt", "text", "children"):
        return "yes"
    inside = [name_of(k) for k in node.kids]
    if "yes" in inside:
        return "yes"
    if "maybe" in inside or node.spread or (node.custom and not ICON.search(node.tag)):
        return "maybe"
    return "no"


def key_of(value):
    """Something to compare an id with a label's `for`, for plain values and expressions."""
    return ("code", re.sub(r"\s+", "", value.text)) if isinstance(value, Expr) else ("text", value)


# --- markup rules --------------------------------------------------------------------------------------------------

def markup_findings(doc, path):
    def add(kind, criterion, el, problem, fix):
        found.append(finding(kind, criterion, path, el.line, problem, el.source, fix))

    found = []
    labels = {}
    for el in doc.elements:
        if isinstance(el.get("for"), (str, Expr)):
            labels.setdefault(key_of(el.get("for")), el)
    for el in doc.elements:
        tag = el.tag
        if tag == "html" and not el.filled("lang"):
            add("check" if el.spread else "failure", "3.1.1", el, "The page does not say what language it is in.",
                'Add lang, for example lang="en".')
        if tag == "meta" and str(el.get("name")).lower() == "viewport" and isinstance(el.get("content"), str):
            content = el.get("content").lower().replace(" ", "")
            limit = re.search(rf"maximum-scale=({NUMBER})(?![\d.])", content)
            if re.search(r"user-scalable=(no|0)", content) or (limit and float(limit[1]) < 2):
                add("failure", "1.4.4", el, "The viewport setting stops people from zooming to 200%.",
                    "Remove user-scalable and maximum-scale.")
        if inside(el, removed):
            continue
        if inside(el, lambda e: is_true(e.get("aria-hidden"))):
            focus = "no" if el.custom else takes_focus(el)
            if focus != "no":
                add("failure" if focus == "yes" else "check", "4.1.2", el,
                    "A control that takes focus is inside content hidden from assistive technology.",
                    "Remove aria-hidden, or hide the content from everyone with hidden or inert.")
            continue
        if tag == "img" and el.get("alt") is None and el.get("role") not in ("presentation", "none") \
                and not el.filled("aria-label", "aria-labelledby", "title"):
            add("check" if el.spread else "failure", "1.1.1", el, "The image has no alt attribute.",
                'Describe its purpose in alt, or use alt="" if it is decoration.')
        clicks(el, add)
        controls(el, labels, doc, add)
        tabindex = el.get("tabindex")
        order = tabindex.text if isinstance(tabindex, Expr) else tabindex
        if isinstance(order, str) and re.fullmatch(r"\s*[1-9]\d*\s*", order):
            add("check", "2.4.3", el, "A positive tabindex moves this ahead of everything else in the tab order.",
                "Use 0 and put the element where it belongs in the source.")
        if is_true(el.get("draggable")) and not el.custom:
            add("check", "2.5.7", el, "This can be dragged; look for a way to do the same without dragging.",
                "Offer buttons or a menu that do the same thing.")
    pages = [e for e in doc.elements if e.tag == "head"]
    if pages and not any(e.tag == "title" and name_of(e) == "yes" for e in doc.elements):
        unknown = doc.dialect != "html" or any(e.custom for e in doc.elements)
        add("check" if unknown else "failure", "2.4.2", pages[0], "The page has no title.",
            "Add a <title> that names this page.")
    return found


def clicks(el, add):
    if el.get("onclick") is None or el.custom or el.tag in NATIVE_CONTROLS or el.tag == "":
        return
    if (el.tag in ("a", "area") and el.get("href") is not None) or el.get("role") in ("presentation", "none"):
        return
    missing = []
    if el.get("role") is None:
        missing.append("a role")
    if el.get("tabindex") is None:
        missing.append("a tabindex")
    if el.get("onkeydown", "onkeyup", "onkeypress") is None:
        missing.append("a key handler")
    if not missing:
        return
    has_control = any(isinstance(k, El) and (k.tag in ("button", "input", "select", "textarea")
                                             or (k.tag == "a" and k.get("href") is not None)) for k in descendants(el))
    unsure = el.spread or has_control
    add("check" if unsure else "failure", "2.1.1", el,
        f"<{el.tag}> reacts to a click but is missing {', '.join(missing)}, so a keyboard cannot use it."
        + (" It holds a real control or takes other props, so confirm the same action has a keyboard path." if unsure else ""),
        "Use a <button type=\"button\"> (or <a href> for navigation).")


def descendants(node):
    for kid in node.kids:
        if not isinstance(kid, str):
            yield kid
            yield from descendants(kid)


def controls(el, labels, doc, add):
    tag, kind = el.tag, el.get("type")
    kind = kind.lower() if isinstance(kind, str) else kind
    role = el.get("role")
    if tag == "button" or role == "button" or (tag == "a" and el.get("href") is not None):
        named = name_of(el)
        by_label = el.get("id") is not None and key_of(el.get("id")) in labels
        if named != "yes" and not by_label:
            what = "link" if tag == "a" and role != "button" else "button"
            add("failure" if named == "no" else "check", "4.1.2", el,
                f"The {what} has no text or label that assistive technology can read."
                if named == "no" else f"The {what} may have no name: its content comes from another component.",
                "Add visible text, or aria-label when it shows only an icon.")
        return
    if tag not in ("input", "select", "textarea") or kind in ("hidden", "submit", "reset"):
        return
    if kind == "button":
        if not el.filled("value", "aria-label", "aria-labelledby", "title"):
            add("check" if el.spread else "failure", "4.1.2", el, "The button has no name.", "Give it a value.")
        return
    if kind == "image":
        if not el.filled("alt", "aria-label", "aria-labelledby", "title"):
            add("check" if el.spread else "failure", "1.1.1", el, "The image button has no alt.", "Say what it does in alt.")
        return
    if el.filled("aria-label", "aria-labelledby", "title"):
        return
    label = labels.get(key_of(el.get("id"))) if el.get("id") is not None else None
    unsure = el.spread or isinstance(kind, Expr)
    up = el.parent
    while label is None and up is not None:
        if isinstance(up, El):
            if up.tag == "label":
                label = up
            elif up.custom:
                unsure = True  # the component around it may supply a label
        up = up.parent
    if label is not None:
        named = name_of(label)
        if named == "yes":
            return
        unsure = unsure or named == "maybe"
    if el.get("id") is not None and doc.dialect != "html":
        unsure = True  # the label may be in the file that uses this one
    if el.filled("placeholder"):
        add("check", "3.3.2", el, "The only label is a placeholder, which disappears as soon as someone types.",
            "Add a visible <label>.")
    elif unsure:
        add("check", "4.1.2", el, f"No label for this <{tag}> in this file.", "Confirm a <label> names it where it is used.")
    else:
        add("failure", "4.1.2", el, f"The <{tag}> has no label.", "Add a <label> tied to it with for and id.")


# --- css rules -----------------------------------------------------------------------------------------------------

NAMED = {"black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255),
         "gray": (128, 128, 128), "grey": (128, 128, 128), "silver": (192, 192, 192), "yellow": (255, 255, 0),
         "orange": (255, 165, 0), "purple": (128, 0, 128), "navy": (0, 0, 128), "teal": (0, 128, 128),
         "maroon": (128, 0, 0), "olive": (128, 128, 0), "lime": (0, 255, 0), "aqua": (0, 255, 255),
         "cyan": (0, 255, 255), "fuchsia": (255, 0, 255), "magenta": (255, 0, 255), "pink": (255, 192, 203),
         "lightgray": (211, 211, 211), "lightgrey": (211, 211, 211), "darkgray": (169, 169, 169),
         "darkgrey": (169, 169, 169), "dimgray": (105, 105, 105), "dimgrey": (105, 105, 105),
         "whitesmoke": (245, 245, 245), "tomato": (255, 99, 71), "crimson": (220, 20, 60)}


def color(text):
    """(r, g, b) for one opaque colour written as a plain value, else None."""
    text = text.replace("!important", "").strip().lower()
    if text in NAMED:
        return NAMED[text]
    hexa = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", text)
    if hexa:
        digits = hexa[1] if len(hexa[1]) > 4 else "".join(c * 2 for c in hexa[1])
        if digits[6:] not in ("", "ff"):
            return None
        return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))
    call = re.fullmatch(r"(rgb|hsl)a?\(([^()]*)\)", text)
    if not call:
        return None
    parts = [p for p in re.split(r"[\s,/]+", call[2].strip()) if p]
    if len(parts) not in (3, 4) or (len(parts) == 4 and parts[3] not in ("1", "1.0", "100%")):
        return None
    if not all(re.fullmatch(rf"[-+]?{NUMBER}(%|deg)?", p) for p in parts[:3]):
        return None
    try:
        if call[1] == "rgb":
            values = [float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts[:3]]
        else:
            h, s, l = (float(re.sub(r"(deg|%)$", "", p)) for p in parts[:3])
            values = [v * 255 for v in colorsys.hls_to_rgb(h % 360 / 360, l / 100, s / 100)]
    except ValueError:
        return None
    return tuple(min(255, max(0, round(v))) for v in values)


def luminance(rgb):
    r, g, b = (v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    high, low = sorted((luminance(one), luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def css_rules(source, first_line=1):
    """Yield (selector, {property: value}, line) for each rule, with nesting and @media read through."""
    source = re.sub(r"/\*.*?(\*/|$)", lambda m: re.sub(r"[^\n]", " ", m[0]), source, flags=re.S)
    stack, buffer, begun, i, line = [], "", None, 0, first_line
    out = []

    def declare():
        name, colon, value = buffer.partition(":")
        if stack and colon:
            stack[-1][1][name.strip().lower()] = value.strip()

    while i < len(source):
        c = source[i]
        if c in "'\"" or source[i:i + 4].lower() == "url(":
            end = source.find(c if c in "'\"" else ")", i + 1)
            end = len(source) if end < 0 else end + 1
            buffer += source[i:end]
            line += source.count("\n", i, end)
            i = end
            continue
        if c == "{":
            prelude = re.sub(r"\s+", " ", buffer).strip()
            outer = stack[-1][0] if stack else ""
            if prelude.startswith("@"):
                skip = re.match(r"@(-\w+-)?(keyframes|font-face|property|page|counter-style)", prelude)
                selector = None if skip or outer is None else outer
            elif outer is None:
                selector = None
            elif outer:
                selector = prelude.replace("&", outer) if "&" in prelude else outer + " " + prelude
            else:
                selector = prelude
            stack.append((selector, {}, begun or line))
            buffer, begun = "", None
        elif c in ";}":
            declare()
            buffer, begun = "", None
            if c == "}" and stack:
                selector, declarations, at = stack.pop()
                if selector and declarations:
                    out.append((selector, declarations, at))
        else:
            if begun is None and not c.isspace():
                begun = line
            buffer += c
        line += c == "\n"
        i += 1
    if stack or buffer.strip():
        raise Unreadable
    return out


FOCUS = re.compile(r":focus(-visible|-within)?")
NOT_FOCUS_VISIBLE = re.compile(r":not\(\s*:focus-visible\s*\)")


DISABLED = re.compile(r""":disabled|\[disabled|\[aria-disabled\s*=\s*["']?true""")


def removes_outline(rule):
    outline = rule.get("outline", "").replace("!important", "").strip().lower()
    return (outline in ("none", "0", "0px") or "transparent" in outline
            or rule.get("outline-style", "").startswith("none") or rule.get("outline-width", "") in ("0", "0px"))


def shows_focus(rule):
    """'yes' for a ring or border, 'maybe' for a change whose visibility has to be seen."""
    ring = rule.get("outline") or rule.get("outline-style")
    if ring and not removes_outline(rule):
        return "yes"
    for name, value in rule.items():
        value = value.replace("!important", "").strip()
        if (name == "box-shadow" and value != "none") or (
                name.startswith("border") and name != "border-radius" and not re.match(r"(none|0(px)?)(\s|$)", value)):
            return "yes"
    return "maybe" if any(n.startswith(("background", "color", "text-decoration", "transform")) for n in rule) else "no"


def css_findings(rules, path):
    """Findings, and how many rules set both colours but not as plain values."""
    found, unread = [], 0
    selectors = [(part.strip(), rule, line) for sel, rule, line in rules for part in split_selector(sel)]
    focused = {}
    for sel, rule, _ in selectors:
        if FOCUS.search(sel) and not NOT_FOCUS_VISIBLE.search(sel):
            style = focused.setdefault(FOCUS.sub("", sel).strip(), {})
            if "outline" in rule:  # the shorthand resets the parts set earlier
                for part in ("outline-style", "outline-width"):
                    style.pop(part, None)
            style.update(rule)  # later rules win
    shown = {base: shows_focus(style) for base, style in focused.items()}
    done = set()
    for sel, rule, line in selectors:
        if not removes_outline(rule) or NOT_FOCUS_VISIBLE.search(sel) or line in done:
            continue
        base = FOCUS.sub("", sel).strip()
        state = shown.get(base, "no")
        if state == "yes":
            continue
        certain = FOCUS.search(sel) or re.search(r"(^|[\s>+~])(\*|a|button|input|select|textarea|summary)(?![\w-])", sel)
        elsewhere = any(shown.get(b) == "yes" for b in ("", "*"))
        done.add(line)
        found.append(finding(
            "failure" if certain and state == "no" and not elsewhere else "check", "2.4.7", path, line,
            "The focus outline is removed and nothing in this file clearly replaces it.",
            f"{sel} {{ outline: {rule.get('outline') or 'none'} }}",
            "Add a :focus-visible rule with an outline that stands out at 3:1."))
    for sel, rule, line in rules:
        front, back = rule.get("color"), rule.get("background-color") or rule.get("background")
        if not front or not back or all(DISABLED.search(re.sub(r":not\([^)]*\)", "", s)) for s in split_selector(sel)):
            continue
        fg, bg = color(front), color(back)
        if fg is None or bg is None:
            unread += 1
            continue
        ratio = contrast(fg, bg)
        size = font_px(rule.get("font-size", ""))
        weight = rule.get("font-weight", "")
        bold = weight.startswith("bold") or (weight[:3].isdigit() and int(weight[:3]) >= 700)
        large = size is not None and (size >= 24 or (size >= 18.66 and bold))
        need = 3 if large else 4.5
        if ratio >= need:
            continue
        unsure = size is None and ratio >= 3
        shown_ratio = int(ratio * 100) / 100  # never round a miss up to a pass
        found.append(finding(
            "check" if unsure else "failure", "1.4.3", path, line,
            f"Text contrast is {shown_ratio:.2f}:1 and needs {need}:1."
            + (" It passes only if the text is large (24px, or 18.66px bold)." if unsure else ""),
            f"{sel} {{ color: {front}; background: {back} }}", "Darken or lighten one of the two colours."))
    return found, unread


def split_selector(selector):
    return re.split(r",(?![^(]*\))", selector)


def font_px(text):
    """A size in pixels, or None: rem and em depend on sizes set elsewhere."""
    size = re.fullmatch(rf"({NUMBER})(px|pt)", text.replace("!important", "").strip())
    return float(size[1]) * {"px": 1, "pt": 4 / 3}[size[2]] if size else None


# --- files and output ----------------------------------------------------------------------------------------------

def finding(kind, criterion, path, line, problem, evidence, fix):
    name, level, new = CRITERIA[criterion]
    evidence = evidence if len(evidence) <= 160 else evidence[:157] + "..."
    return {"kind": kind, "criterion": criterion, "name": name, "level": level, "new_in_2_2": new, "file": path,
            "line": line, "problem": problem, "evidence": evidence, "fix": fix}


def check_file(path):
    """(findings, notes) for one supported file. Raises OSError or UnicodeDecodeError if it cannot be read."""
    with open(path, encoding="utf-8-sig") as handle:
        source = handle.read()
    suffix = os.path.splitext(path)[1].lower()
    notes, sheets, found = [], [], []
    if suffix == ".css":
        sheets.append((source, 1))
    else:
        dialect = MARKUP[suffix]
        if dialect == "astro":
            front = re.match(r"\s*---[^\S\n]*\n.*?\n---[^\S\n]*(?=\n|$)", source, re.S)
            if front:  # blank the script but keep its lines, so line numbers stay right
                source = re.sub(r"[^\n]", " ", front[0]) + source[front.end():]
        doc = Markup(source, dialect)
        found += markup_findings(doc, path)
        if doc.stopped:
            notes.append(f"stopped reading at line {doc.stopped}; the rest was not checked")
        notes += [f"the <style> at line {line} is built by code and was not checked" for line in doc.unread_styles]
        for el, css, line in doc.styles:
            if isinstance(el.get("lang"), str) and el.get("lang") != "css":
                notes.append(f"<style lang=\"{el.get('lang')}\"> at line {el.line} was not checked")
            else:
                sheets.append((css, line))
        for el in doc.elements:
            if isinstance(el.get("style"), str):
                sheets.append((f"<{el.tag} style> {{{el.get('style')}}}", el.line))
    unread = 0
    for css, line in sheets:
        try:
            more, skipped = css_findings(css_rules(css, line), path)
            found += more
            unread += skipped
        except Unreadable:
            notes.append(f"the CSS starting at line {line} is not closed properly and was not checked")
    if unread:
        notes.append(f"{unread} colour pair(s) use variables, transparency or images; measure them in a browser")
    return sorted(found, key=lambda f: f["line"]), notes


def collect(paths):
    """(files to check, [(path, reason)], count of other files). `bad` marks named paths that cannot be used."""
    files, skipped, other, bad = [], [], 0, False
    for path in paths:
        suffix = os.path.splitext(path)[1].lower()
        if os.path.isdir(path):
            for folder, names, entries in os.walk(path):
                for name in sorted(n for n in names if n in IGNORED_DIRS):
                    skipped.append((os.path.join(folder, name) + os.sep, "folder of installed or generated files"))
                names[:] = sorted(n for n in names if n not in IGNORED_DIRS)
                for entry in sorted(entries):
                    end = os.path.splitext(entry)[1].lower()
                    if end in SUPPORTED:
                        files.append(os.path.join(folder, entry))
                    elif end in UNSUPPORTED:
                        skipped.append((os.path.join(folder, entry), f"{end} files are not supported"))
                    else:
                        other += 1
        elif not os.path.exists(path):
            skipped.append((path, "not found"))
            bad = True
        elif suffix in SUPPORTED:
            files.append(path)
        else:
            skipped.append((path, f"{suffix or 'extensionless'} files are not supported"))
    return list(dict.fromkeys(files)), skipped, other, bad


def run(paths):
    files, skipped, other, bad = collect(paths)
    checked, findings, notes = [], [], []
    for path in files:
        try:
            found, said = check_file(path)
        except (OSError, UnicodeDecodeError) as error:
            skipped.append((path, "could not be read as UTF-8" if isinstance(error, UnicodeDecodeError) else
                            f"could not be opened ({error.strerror})"))
            bad = True
            continue
        checked.append(path)
        findings += found
        notes += [{"file": path, "note": n} for n in said]
    failures = [f for f in findings if f["kind"] == "failure"]
    return {
        "checked": checked,
        "skipped": [{"file": p, "reason": r} for p, r in skipped],
        "other_files": other,
        "notes": notes,
        "failures_2_1": sum(not f["new_in_2_2"] for f in failures),
        "failures_new_in_2_2": sum(f["new_in_2_2"] for f in failures),
        "to_check": len(findings) - len(failures),
        "findings": findings,
    }, (2 if bad or not checked else 1 if failures else 0)


def text(result):
    out = []
    for kind, title in (("failure", "FAILURES"), ("check", "CHECK BY HAND OR IN A BROWSER")):
        group = [f for f in result["findings"] if f["kind"] == kind]
        if group:
            out.append(f"{title} ({len(group)})")
        for f in sorted(group, key=lambda f: f["new_in_2_2"]):
            out += [f"  {f['file']}:{f['line']}  {f['criterion']} {f['name']} ({f['level']}"
                    + (", new in 2.2)" if f["new_in_2_2"] else ")"),
                    f"    {f['problem']}", f"    Found: {f['evidence']}", f"    Fix: {f['fix']}"]
    if result["notes"]:
        out.append("PARTLY CHECKED")
        out += [f"  {n['file']}: {n['note']}" for n in result["notes"]]
    if result["skipped"]:
        out.append(f"SKIPPED ({len(result['skipped'])})")
        out += [f"  {s['file']}: {s['reason']}" for s in result["skipped"]]
    if result["other_files"]:
        out.append(f"{result['other_files']} other file(s) in these folders are not interface code.")
    if not result["checked"]:
        out.append("NOTHING WAS CHECKED. This is not a pass.")
    else:
        failures = result["failures_2_1"] + result["failures_new_in_2_2"]
        out.append(f"Checked {len(result['checked'])} file(s): {failures} failure(s), {result['to_check']} to check.")
        out.append("Most WCAG criteria cannot be judged from source, so finding nothing here is not a pass.")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find WCAG failures that can be proven from source code.")
    parser.add_argument("paths", nargs="+", metavar="PATH", help="HTML, JSX, TSX, Astro or CSS files, or folders")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    options = parser.parse_args(argv)
    result, status = run(options.paths)
    print(json.dumps(result, indent=2, ensure_ascii=False) if options.json else text(result))
    return status


if __name__ == "__main__":
    sys.exit(main())
