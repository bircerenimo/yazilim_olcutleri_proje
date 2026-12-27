"""Java kaynak kodunu tree-sitter ile ayrıştırıp sınıf düzeyinde bir tasarım modeli çıkarır.

Model yalnızca QMOOD metriklerinin ihtiyaç duyduğu bilgileri tutar: tür bildirimleri
(sınıf, arayüz, enum, record), üst türler, alanlar ve metotlar. Anonim sınıflar ve
metot gövdesi içindeki yerel sınıflar tasarımın parçası sayılmadığı için alınmaz.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import tree_sitter_java as tsj
from tree_sitter import Language, Node, Parser

JAVA = Language(tsj.language())

TYPE_KINDS = {
    "class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "record_declaration": "record",
}

PRIMITIVE_NODES = {"integral_type", "floating_point_type", "boolean_type", "void_type"}


@dataclass
class FieldInfo:
    name: str
    type_refs: List[str]
    visibility: str
    is_static: bool


@dataclass
class MethodInfo:
    name: str
    param_types: List[str]
    param_type_refs: List[List[str]]
    visibility: str
    is_static: bool
    is_abstract: bool
    is_constructor: bool
    signature_types: List[str] = field(default_factory=list)
    type_parameters: Dict[str, str] = field(default_factory=dict)


@dataclass
class FileContext:
    path: str
    package: str
    imports: Dict[str, str] = field(default_factory=dict)
    wildcard_imports: List[str] = field(default_factory=list)


@dataclass
class TypeInfo:
    fqn: str
    name: str
    kind: str
    is_abstract: bool
    outer: Optional[str]
    context: FileContext
    supertype_refs: List[str] = field(default_factory=list)
    fields: List[FieldInfo] = field(default_factory=list)
    methods: List[MethodInfo] = field(default_factory=list)
    type_parameters: Dict[str, str] = field(default_factory=dict)
    supertype_arguments: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def package(self) -> str:
        return self.context.package


def _text(node: Node) -> str:
    return node.text.decode("utf-8")


def _descendants(node: Node):
    stack = list(node.children)
    while stack:
        n = stack.pop()
        yield n
        stack.extend(n.children)


def _modifiers(node: Node) -> Optional[Node]:
    for child in node.children:
        if child.type == "modifiers":
            return child
    return None


def _modifier_words(node: Node) -> set:
    mods = _modifiers(node)
    if mods is None:
        return set()
    return {_text(c) for c in mods.children if c.type not in ("marker_annotation", "annotation")}


def type_refs(node: Optional[Node]) -> List[str]:
    """Bir tür ifadesinde geçen sınıf adlarını (generic argümanlar dahil) döndürür."""
    refs: List[str] = []
    if node is None:
        return refs

    def walk(n: Node) -> None:
        if n.type in PRIMITIVE_NODES or n.type in ("marker_annotation", "annotation"):
            return
        if n.type == "type_identifier":
            refs.append(_text(n))
            return
        if n.type == "scoped_type_identifier":
            if any(d.type in ("type_arguments", "annotation", "marker_annotation") for d in _descendants(n)):
                # Outer<T>.Inner gibi nadir durumlar: parçaları ayrı ayrı gez.
                for c in n.children:
                    walk(c)
            else:
                refs.append("".join(_text(n).split()))
            return
        for c in n.children:
            walk(c)

    walk(node)
    return refs


def normalized_type(node: Optional[Node]) -> str:
    """İmza karşılaştırması için türün sade biçimi: generic argümanlar ve paket öneki atılır."""
    if node is None:
        return ""
    if node.type == "generic_type":
        return normalized_type(node.children[0])
    if node.type == "array_type":
        element = node.child_by_field_name("element")
        dims = node.child_by_field_name("dimensions")
        return normalized_type(element) + ("[]" * _text(dims).count("[") if dims else "[]")
    if node.type == "scoped_type_identifier":
        return _text(node).split(".")[-1].split("<")[0]
    return _text(node).split("<")[0].strip()


def signature_type(node: Optional[Node]) -> str:
    """Generic argümanları siler; paket adını ve dizi boyutunu korur."""
    if node is None:
        return ""
    if node.type == "generic_type":
        return signature_type(node.named_children[0])
    if node.type == "array_type":
        dims = node.child_by_field_name("dimensions")
        return signature_type(node.child_by_field_name("element")) + "[]" * (_text(dims).count("[") if dims else 1)
    return "".join(_text(node).split())


def _type_parameters(node: Node) -> Dict[str, str]:
    params = node.child_by_field_name("type_parameters")
    result = {}
    for p in (params.named_children if params else []):
        name = next((c for c in p.named_children if c.type == "type_identifier"), None)
        bound = next((c for c in p.named_children if c.type == "type_bound"), None)
        if name is not None:
            result[_text(name)] = signature_type(bound.named_children[0]) if bound and bound.named_children else "java.lang.Object"
    return result


def _super_arguments(node: Node) -> Dict[str, List[str]]:
    result = {}
    for c in node.named_children:
        if c.type not in ("superclass", "super_interfaces", "extends_interfaces"):
            continue
        for n in [c, *_descendants(c)]:
            if n.type == "generic_type":
                args = next((a for a in n.named_children if a.type == "type_arguments"), None)
                result[signature_type(n.named_children[0])] = [signature_type(a) for a in args.named_children] if args else []
    return result


def _visibility(words: set, default: str) -> str:
    for v in ("public", "protected", "private"):
        if v in words:
            return v
    return default


def _params(method: Node):
    params = method.child_by_field_name("parameters")
    result = []
    if params is None:
        return result
    for p in params.children:
        if p.type == "formal_parameter":
            t = p.child_by_field_name("type")
            result.append((normalized_type(t), type_refs(t)))
        elif p.type == "spread_parameter":
            t = next((c for c in p.children if c.type not in ("modifiers", "...", "variable_declarator")), None)
            result.append((normalized_type(t) + "[]", type_refs(t)))
    return result


def _signature_params(method: Node) -> List[str]:
    params = method.child_by_field_name("parameters")
    result = []
    for p in (params.named_children if params else []):
        if p.type == "formal_parameter":
            raw = signature_type(p.child_by_field_name("type"))
            dims = p.child_by_field_name("dimensions")
            result.append(raw + "[]" * (_text(dims).count("[") if dims else 0))
        elif p.type == "spread_parameter":
            t = next((c for c in p.named_children if c.type not in ("modifiers", "variable_declarator")), None)
            result.append(signature_type(t) + "[]")
    return result


def _method(node: Node, owner_kind: str, is_constructor: bool) -> MethodInfo:
    words = _modifier_words(node)
    in_interface = owner_kind == "interface"
    visibility = _visibility(words, "public" if in_interface else "package")
    body = node.child_by_field_name("body")
    is_static = "static" in words
    is_abstract = (not is_constructor) and body is None and "native" not in words
    name_node = node.child_by_field_name("name")
    params = _params(node)
    return MethodInfo(
        name=_text(name_node) if name_node is not None else "<init>",
        param_types=[p[0] for p in params],
        param_type_refs=[p[1] for p in params],
        visibility=visibility,
        is_static=is_static,
        is_abstract=is_abstract,
        is_constructor=is_constructor,
        signature_types=_signature_params(node),
        type_parameters=_type_parameters(node),
    )


def _fields(node: Node, owner_kind: str) -> List[FieldInfo]:
    words = _modifier_words(node)
    in_interface = owner_kind == "interface"
    visibility = _visibility(words, "public" if in_interface else "package")
    is_static = "static" in words or in_interface
    t = node.child_by_field_name("type")
    refs = type_refs(t)
    out = []
    for c in node.children:
        if c.type == "variable_declarator":
            name = c.child_by_field_name("name")
            out.append(FieldInfo(_text(name), refs, visibility, is_static))
    return out


def _supertype_refs(node: Node) -> List[str]:
    refs: List[str] = []
    sup = node.child_by_field_name("superclass")
    if sup is not None:
        for c in sup.children:
            if c.type not in ("extends",):
                refs.extend(type_refs(c)[:1])
    for c in node.children:
        if c.type in ("super_interfaces", "extends_interfaces"):
            for tl in c.children:
                if tl.type == "type_list":
                    for t in tl.children:
                        if t.type != ",":
                            refs.extend(type_refs(t)[:1])
    return refs


def _collect_types(node: Node, ctx: FileContext, outer: Optional[TypeInfo], out: List[TypeInfo]) -> None:
    kind = TYPE_KINDS[node.type]
    name = _text(node.child_by_field_name("name"))
    fqn = f"{outer.fqn}.{name}" if outer else (f"{ctx.package}.{name}" if ctx.package else name)
    words = _modifier_words(node)
    info = TypeInfo(
        fqn=fqn,
        name=name,
        kind=kind,
        is_abstract=("abstract" in words) or kind == "interface",
        outer=outer.fqn if outer else None,
        context=ctx,
        supertype_refs=_supertype_refs(node),
        type_parameters=_type_parameters(node),
        supertype_arguments=_super_arguments(node),
    )
    out.append(info)

    if kind == "record":
        params = node.child_by_field_name("parameters")
        if params is not None:
            for p in params.children:
                if p.type == "formal_parameter":
                    pname = p.child_by_field_name("name")
                    info.fields.append(FieldInfo(_text(pname), type_refs(p.child_by_field_name("type")), "private", False))
                elif p.type == "spread_parameter":  # değişken sayıda bileşen: record R(Foo... b)
                    t = next(c for c in p.named_children if c.type not in ("modifiers", "variable_declarator"))
                    var = next(c for c in p.named_children if c.type == "variable_declarator")
                    info.fields.append(FieldInfo(_text(var.child_by_field_name("name")), type_refs(t), "private", False))

    body = node.child_by_field_name("body")
    if body is None:
        return
    members: Iterable[Node] = body.children
    if kind == "enum":
        decls = next((c for c in body.children if c.type == "enum_body_declarations"), None)
        members = decls.children if decls is not None else []
    for m in members:
        if m.type in TYPE_KINDS:
            _collect_types(m, ctx, info, out)
        elif m.type in ("field_declaration", "constant_declaration"):
            info.fields.extend(_fields(m, kind))
        elif m.type == "method_declaration":
            info.methods.append(_method(m, kind, is_constructor=False))
        elif m.type in ("constructor_declaration", "compact_constructor_declaration"):
            info.methods.append(_method(m, kind, is_constructor=True))
        elif m.type == "annotation_type_declaration":
            _collect_annotation_members(m, ctx, info, out)


def _collect_annotation_members(node: Node, ctx: FileContext, outer: Optional[TypeInfo], out: List[TypeInfo]) -> None:
    """Annotation türleri sayılmaz; ancak gövdelerinde tanımlanan iç türler (ör. StructuredPrompt.Util) sayılır."""
    name = _text(node.child_by_field_name("name"))
    fqn = f"{outer.fqn}.{name}" if outer else (f"{ctx.package}.{name}" if ctx.package else name)
    holder = TypeInfo(fqn=fqn, name=name, kind="annotation", is_abstract=True,
                      outer=outer.fqn if outer else None, context=ctx)
    body = node.child_by_field_name("body")
    for m in (body.children if body is not None else []):
        if m.type in TYPE_KINDS:
            _collect_types(m, ctx, holder, out)
        elif m.type == "annotation_type_declaration":
            _collect_annotation_members(m, ctx, holder, out)


def parse_file(path: Path, parser: Optional[Parser] = None) -> List[TypeInfo]:
    parser = parser or Parser(JAVA)
    tree = parser.parse(path.read_bytes())
    root = tree.root_node
    ctx = FileContext(path=str(path), package="")
    types: List[TypeInfo] = []
    for node in root.children:
        if node.type == "package_declaration":
            ident = next(c for c in node.children if c.type in ("scoped_identifier", "identifier"))
            ctx.package = _text(ident)
        elif node.type == "import_declaration":
            ident = next(c for c in node.children if c.type in ("scoped_identifier", "identifier"))
            target = _text(ident)
            if any(c.type == "asterisk" for c in node.children):
                ctx.wildcard_imports.append(target)
            else:
                ctx.imports[target.split(".")[-1]] = target
        elif node.type in TYPE_KINDS:
            _collect_types(node, ctx, None, types)
        elif node.type == "annotation_type_declaration":
            _collect_annotation_members(node, ctx, None, types)
    return types


def parse_tree(root: Path) -> List[TypeInfo]:
    """Bir klasördeki tüm .java dosyalarını ayrıştırır. Sonuç sırası dosya adına göre sabittir."""
    parser = Parser(JAVA)
    types: List[TypeInfo] = []
    for path in sorted(root.rglob("*.java")):
        if path.name in ("package-info.java", "module-info.java"):
            continue
        types.extend(parse_file(path, parser))
    return types


def parse_errors(root: Path) -> List[str]:
    """Sözdizimi hatası içeren dosyaları listeler (ayrıştırıcının doğrulanması için)."""
    parser = Parser(JAVA)
    bad = []
    for path in sorted(root.rglob("*.java")):
        if parser.parse(path.read_bytes()).root_node.has_error:
            bad.append(str(path))
    return bad
