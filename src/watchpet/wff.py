"""Small builders for Watch Face Format XML."""

import xml.etree.ElementTree as ET

from .canvas import DESIGN

W = DESIGN
C = W / 2


def el(tag: str, *children: ET.Element | None, **attrs) -> ET.Element:
    e = ET.Element(tag, {k.rstrip("_"): str(v) for k, v in attrs.items()})
    e.extend(c for c in children if c is not None)
    return e


def font(text: str | ET.Element = "", size: float = 16, family: str = "fredoka", color="#ffffffff", **kw) -> ET.Element:
    f = el("Font", family=family, size=size, color=color, **kw)
    if isinstance(text, str):
        f.text = text
    else:
        f.append(text)
    return f


def template(fmt: str, *exprs: str) -> ET.Element:
    t = el("Template", *(el("Parameter", expression=e) for e in exprs))
    t.text = fmt
    return t


def transform(target: str, value: str) -> ET.Element:
    return el("Transform", target=target, value=value)


def group(name: str, *kids: ET.Element | None, box=(0, 0, W, W), **attrs) -> ET.Element:
    x, y, w, h = box
    return el("Group", *kids, name=name, x=x, y=y, width=w, height=h, **attrs)


def compute(name: str, expr: str, source: str = "width") -> ET.Element:
    """An invisible node whose ``source`` ("width" for numbers, "tintColor" for colours) carries ``expr``;
    readable anywhere as [REFERENCE.name]."""
    default = "#ffffffff" if source == "tintColor" else "-1"
    return el(
        "PartDraw",
        transform(source, expr),
        el("Reference", name=name, source=source, defaultValue=default),
        el("Rectangle", el("Fill", color="#00000000"), x=0, y=0, width=1, height=1),
        x=0,
        y=0,
        width=1,
        height=1,
        tintColor="#ffffffff",
    )


def condition(cases: list[tuple[str, list[ET.Element]]], default: list[ET.Element]) -> ET.Element:
    exprs = el("Expressions", *(el("Expression", name=f"c{i}") for i in range(len(cases))))
    for e, (expr, _) in zip(exprs, cases, strict=True):
        e.text = expr
    compares = [el("Compare", *parts, expression=f"c{i}") for i, (_, parts) in enumerate(cases)]
    return el("Condition", exprs, *compares, el("Default", *default))


def listing(cid: str, options: dict[str, ET.Element]) -> ET.Element:
    return el("ListConfiguration", *(el("ListOption", body, id=k) for k, body in options.items()), id=cid)


def ambient_hidden() -> ET.Element:
    return el("Variant", mode="AMBIENT", target="alpha", value=0)


def to_xml(root: ET.Element) -> bytes:
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
