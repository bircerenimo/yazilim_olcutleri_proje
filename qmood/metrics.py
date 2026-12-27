"""Sınıf düzeyinde QMOOD metrikleri ve sistem düzeyinde tasarım özellikleri.

Tanımlar Bansiya ve Davis (2002) çalışmasındaki metrik tanımlarını izler. Java'ya
uyarlanırken verilen kararlar ilgili hesabın yanındaki yorumlarda ve README'de yazılıdır.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from statistics import mean
from typing import Dict, List, Optional, Set

from .javaparse import TypeInfo

DESIGN_PROPERTIES = ["DSC", "NOH", "ANA", "DAM", "DCC", "CAM", "MOA", "MFA", "NOP", "CIS", "NOM"]


class Resolver:
    """Kaynak koddaki tür adlarını projede tanımlı türlerin tam adlarına çözer.

    Proje dışındaki türler (JDK, üçüncü taraf kütüphaneler) çözülmez ve None döner;
    QMOOD'daki bağımlılık, birleşim ve kalıtım ölçümleri yalnızca tasarımın kendi
    sınıflarını dikkate alır.
    """

    def __init__(self, types: List[TypeInfo]):
        self.by_fqn: Dict[str, TypeInfo] = {t.fqn: t for t in types}
        self._supers: Dict[str, List[str]] = {}

    def supertypes(self, fqn: str) -> List[str]:
        """Bir türün proje içindeki doğrudan üst türleri (önbellekli)."""
        if fqn not in self._supers:
            self._supers[fqn] = []  # döngü koruması
            t = self.by_fqn[fqn]
            out: List[str] = []
            for ref in t.supertype_refs:
                s = self.resolve(ref, t)
                if s and s != fqn and s not in out:
                    out.append(s)
            self._supers[fqn] = out
        return self._supers[fqn]

    def _member(self, scope: str, raw: str, seen: frozenset = frozenset()) -> Optional[str]:
        """Türün kendi iç türleri ve üst türlerinden kalıtılan iç türler (JLS 8.5)."""
        cand = f"{scope}.{raw}"
        if cand in self.by_fqn:
            return cand
        for s in self.supertypes(scope):
            if s not in seen:
                found = self._member(s, raw, seen | {scope})
                if found:
                    return found
        return None

    def resolve(self, raw: str, owner: TypeInfo) -> Optional[str]:
        raw = raw.strip()
        if not raw:
            return None
        if "." in raw:
            if raw in self.by_fqn:
                return raw
            head, rest = raw.split(".", 1)
            base = self.resolve(head, owner)
            return self._member(base, rest) if base else None
        # 1) Sözcüksel kapsam: türün kendisi, kendi ve kalıtılan iç türleri, dış türleri
        scope: Optional[TypeInfo] = owner
        while scope is not None:
            if scope.name == raw:
                return scope.fqn
            found = self._member(scope.fqn, raw)
            if found:
                return found
            scope = self.by_fqn.get(scope.outer) if scope.outer else None
        ctx = owner.context
        # 2) Tekil import
        if raw in ctx.imports:
            target = ctx.imports[raw]
            return target if target in self.by_fqn else None
        # 3) Aynı paket
        cand = f"{ctx.package}.{raw}" if ctx.package else raw
        if cand in self.by_fqn:
            return cand
        # 4) Joker import (paket.* veya Tür.*)
        for pkg in ctx.wildcard_imports:
            cand = f"{pkg}.{raw}"
            if cand in self.by_fqn:
                return cand
        return None


@dataclass
class ClassMetrics:
    fqn: str
    kind: str
    package: str
    n_supertypes: int
    n_children: int
    ana: int
    dit: int
    dam: Optional[float]
    dcc: int
    cam: Optional[float]
    moa: int
    mfa: Optional[float]
    nop: int
    cis: int
    nom: int
    nom_with_ctors: int
    public_with_ctors: int
    n_fields: int


def compute(types: List[TypeInfo]) -> List[ClassMetrics]:
    r = Resolver(types)
    by_fqn = r.by_fqn

    supers: Dict[str, List[str]] = {}
    for t in types:
        resolved = []
        for ref in t.supertype_refs:
            fqn = r.resolve(ref, t)
            if fqn and fqn != t.fqn and fqn not in resolved:
                resolved.append(fqn)
        supers[t.fqn] = resolved

    children: Dict[str, Set[str]] = defaultdict(set)
    for sub, sups in supers.items():
        for s in sups:
            children[s].add(sub)

    ancestor_cache: Dict[str, Set[str]] = {}

    def ancestors(fqn: str, seen: Optional[Set[str]] = None) -> Set[str]:
        if fqn in ancestor_cache:
            return ancestor_cache[fqn]
        seen = seen or set()
        if fqn in seen:
            return set()
        seen = seen | {fqn}
        acc: Set[str] = set()
        for s in supers.get(fqn, []):
            acc.add(s)
            acc |= ancestors(s, seen)
        acc.discard(fqn)
        ancestor_cache[fqn] = acc
        return acc

    descendant_cache: Dict[str, Set[str]] = {}

    def descendants(fqn: str, seen: Optional[Set[str]] = None) -> Set[str]:
        if fqn in descendant_cache:
            return descendant_cache[fqn]
        seen = seen or set()
        if fqn in seen:
            return set()
        seen = seen | {fqn}
        acc: Set[str] = set()
        for c in children.get(fqn, ()):
            acc.add(c)
            acc |= descendants(c, seen)
        acc.discard(fqn)
        descendant_cache[fqn] = acc
        return acc

    def class_dit(t: TypeInfo) -> int:
        # Yalnızca "extends" zinciri (arayüz gerçekleştirmesi hariç), proje içi üst sınıflar.
        depth, cur, seen = 0, t, set()
        while cur is not None and cur.kind == "class" and cur.fqn not in seen:
            seen.add(cur.fqn)
            parent = None
            for s in supers.get(cur.fqn, []):
                if by_fqn[s].kind == "class":
                    parent = by_fqn[s]
                    break
            if parent is None:
                break
            depth += 1
            cur = parent
        return depth

    def canonical(raw: str, owner: TypeInfo, substitutions=None, method_parameters=None, seen=frozenset()) -> str:
        dims = "[]" * raw.count("[]")
        raw = raw.replace("[]", "")
        substitutions = substitutions or {}
        method_parameters = method_parameters or {}
        if raw in seen:
            return "Object" + dims
        if raw in method_parameters:
            return canonical(method_parameters[raw], owner, substitutions, {}, seen | {raw}) + dims
        if raw in substitutions:
            return substitutions[raw] + dims
        scope = owner
        while scope is not None:
            if raw in scope.type_parameters:
                return canonical(scope.type_parameters[raw], scope, {}, {}, seen | {raw}) + dims
            scope = by_fqn.get(scope.outer)
        resolved = r.resolve(raw, owner)
        if resolved:
            return resolved + dims
        # Proje dışı türler: "List", "java.util.List" ve "import java.util.*" aynı türü gösterir.
        # Paket her zaman bilinemediği için bu türler basit adlarıyla karşılaştırılır.
        return raw.rsplit(".", 1)[-1] + dims

    def signature(m, owner, substitutions=None):
        return (m.name, tuple(canonical(p, owner, substitutions, m.type_parameters)
                              for p in (m.signature_types or m.param_types)))

    def ancestor_views(t: TypeInfo):
        """Üst türlerin parametrelerini alt türdeki somut türlere taşır."""
        result = []
        def visit(child, mapping, path):
            for ref in child.supertype_refs:
                parent_name = r.resolve(ref, child)
                if not parent_name or parent_name in path:
                    continue
                parent = by_fqn[parent_name]
                args = child.supertype_arguments.get(ref, [])
                pm = {name: canonical(args[i], child, mapping) if i < len(args)
                      else canonical(bound, parent) for i, (name, bound) in enumerate(parent.type_parameters.items())}
                result.append((parent, pm, path + [parent_name]))
                visit(parent, pm, path + [parent_name])
        visit(t, {}, [t.fqn])
        return result

    def accessible(m, owner, path):
        if m.is_constructor or m.visibility == "private":
            return False
        if m.is_static and owner.kind == "interface":
            return False
        # Paket erişimi, aradaki herhangi bir tür paket dışına çıktığında kaybolur.
        return m.visibility != "package" or all(by_fqn[x].package == owner.package for x in path)

    results: List[ClassMetrics] = []
    for t in types:
        methods = [m for m in t.methods if not m.is_constructor]

        # DAM: private ve protected alanların tüm alanlara oranı (alanı olmayan sınıfta tanımsız)
        n_fields = len(t.fields)
        hidden = sum(1 for f in t.fields if f.visibility in ("private", "protected"))
        dam = hidden / n_fields if n_fields else None

        # DCC: alan bildirimleri ve metot/yapıcı parametreleriyle doğrudan ilişkili farklı proje sınıfları
        related: Set[str] = set()
        moa = 0
        type_vars: Set[str] = set()
        scope: Optional[TypeInfo] = t
        while scope is not None:  # tür parametreleri aynı adlı proje sınıflarını gölgeler
            type_vars |= set(scope.type_parameters)
            scope = by_fqn.get(scope.outer) if scope.outer else None
        for f in t.fields:
            resolved = {x for x in (r.resolve(ref, t) for ref in f.type_refs if ref not in type_vars) if x}
            if resolved:
                moa += 1  # MOA: türü kullanıcı tanımlı bir sınıf olan veri bildirimi
            related |= resolved
        for m in t.methods:
            for refs in m.param_type_refs:
                related |= {x for x in (r.resolve(ref, t) for ref in refs
                                        if ref not in type_vars and ref not in m.type_parameters) if x}
        related.discard(t.fqn)
        dcc = len(related)

        # CAM: Σ|M_i ∩ T| / (k · |T|), T sınıftaki farklı parametre türleri, k metot sayısı
        param_sets = [set(m.param_types) for m in methods]
        all_params: Set[str] = set().union(*param_sets) if param_sets else set()
        cam = (sum(len(s) for s in param_sets) / (len(param_sets) * len(all_params))) if param_sets and all_params else None

        # MFA: kalıtılan metotlar / (kalıtılan + tanımlanan) metotlar
        own = {signature(m, t) for m in methods}
        inherited = set()
        for at, mapping, path in ancestor_views(t):
            for m in at.methods:
                if accessible(m, at, path):
                    inherited.add(signature(m, at, mapping))
        inherited -= own
        denom = len(inherited) + len(own)
        mfa = len(inherited) / denom if denom else None

        # NOP: soyut olan ya da alt türlerde yeniden tanımlanan (çok biçimli) metotlar
        polymorphic = set()
        for d in descendants(t.fqn):
            dt = by_fqn[d]
            declared = {signature(m, dt) for m in dt.methods
                        if not m.is_constructor and not m.is_static and m.visibility != "private"}
            for at, mapping, path in ancestor_views(dt):
                if at.fqn != t.fqn:
                    continue
                for i, m in enumerate(methods):
                    if accessible(m, at, path) and signature(m, at, mapping) in declared:
                        polymorphic.add(i)
        nop = sum(1 for i, m in enumerate(methods)
                  if not m.is_static and m.visibility != "private" and (m.is_abstract or i in polymorphic))

        cis = sum(1 for m in methods if m.visibility == "public")

        results.append(ClassMetrics(
            fqn=t.fqn,
            kind=t.kind,
            package=t.package,
            n_supertypes=len(supers[t.fqn]),
            n_children=len(children.get(t.fqn, ())),
            ana=len(ancestors(t.fqn)),
            dit=class_dit(t),
            dam=dam,
            dcc=dcc,
            cam=cam,
            moa=moa,
            mfa=mfa,
            nop=nop,
            cis=cis,
            nom=len(methods),
            nom_with_ctors=len(t.methods),
            public_with_ctors=sum(1 for m in t.methods if m.visibility == "public"),
            n_fields=n_fields,
        ))
    return results


def _avg(values) -> float:
    vals = [v for v in values if v is not None]
    return mean(vals) if vals else 0.0


def design_properties(classes: List[ClassMetrics]) -> Dict[str, float]:
    """Sistem düzeyi tasarım özellikleri: DSC ve NOH toplam, diğerleri sınıf ortalaması."""
    noh = sum(1 for c in classes if c.n_supertypes == 0 and c.n_children > 0)
    return {
        "DSC": float(len(classes)),
        "NOH": float(noh),
        "ANA": _avg(c.ana for c in classes),
        "DAM": _avg(c.dam for c in classes),
        "DCC": _avg(c.dcc for c in classes),
        "CAM": _avg(c.cam for c in classes),
        "MOA": _avg(c.moa for c in classes),
        "MFA": _avg(c.mfa for c in classes),
        "NOP": _avg(c.nop for c in classes),
        "CIS": _avg(c.cis for c in classes),
        "NOM": _avg(c.nom for c in classes),
    }
