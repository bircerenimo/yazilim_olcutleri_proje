"""Metot imzası, generic kalıtım, erişim ve import çözümlemesi için küçük Java örnekleri."""
import tempfile
import unittest
from pathlib import Path
from qmood.javaparse import parse_tree
from qmood.metrics import compute


class JavaSignatures(unittest.TestCase):
    def measure(self, files):
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                p = Path(d) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
            return {m.fqn: m for m in compute(parse_tree(Path(d)))}

    def test_same_arity_overloads_are_distinct(self):
        m = self.measure({'Types.java': '''class A { public void f(String x) {} public void f(Integer x) {} }
        class B extends A { public void f(String x) {} }'''})
        self.assertEqual(m['A'].nop, 1)
        self.assertEqual(m['B'].mfa, 0.5)  # f(Integer) kalır, f(String) yeniden tanımlanır.

    def test_overload_is_not_override(self):
        m = self.measure({'Types.java': '''class A { public void f(String x) {} }
        class B extends A { public void f(Integer x) {} }'''})
        self.assertEqual(m['A'].nop, 0)
        self.assertEqual(m['B'].mfa, 0.5)

    def test_generic_override_substitutes_type_parameter(self):
        m = self.measure({'Types.java': '''class A<T> { public void f(T x) {} public void g() {} }
        class B extends A<String> { public void f(String x) {} }'''})
        self.assertEqual(m['A'].nop, 1)
        self.assertEqual(m['B'].mfa, 0.5)

    def test_generic_substitution_through_two_levels(self):
        m = self.measure({'Types.java': '''class A<T> { public void f(T x) {} }
        class B<U> extends A<U> {}
        class C extends B<String> { public void f(String x) {} }'''})
        self.assertEqual(m['A'].nop, 1)
        self.assertEqual(m['C'].mfa, 0)

    def test_package_private_method_not_inherited_across_packages(self):
        m = self.measure({'a/A.java': 'package a; public class A { void f() {} public void g() {} }',
                          'b/B.java': 'package b; public class B extends a.A { public void f() {} }'})
        self.assertEqual(m['a.A'].nop, 0)
        self.assertEqual(m['b.B'].mfa, 0.5)

    def test_private_and_static_descendant_methods_not_polymorphic(self):
        m = self.measure({'a/A.java': 'package a; public class A { void f() {} void g() {} }',
                          'b/B.java': 'package b; public class B extends a.A { private void f() {} public static void g() {} }'})
        self.assertEqual(m['a.A'].nop, 0)

    def test_fully_qualified_and_imported_parameter_same_signature(self):
        m = self.measure({'A.java': '''import java.util.List;
        class A { public void f(java.util.List<String> x) {} }
        class B extends A { public void f(List<String> x) {} }'''})
        self.assertEqual(m['A'].nop, 1)
        self.assertEqual(m['B'].mfa, 0)

    def test_static_import_of_nested_type_is_resolved(self):
        m = self.measure({'a/A.java': 'package a; public class A { public static class Inner {} }',
                          'b/B.java': 'package b; import static a.A.Inner; class B { Inner value; }'})
        self.assertEqual(m['b.B'].dcc, 1)
        self.assertEqual(m['b.B'].moa, 1)

    def test_wildcard_and_single_import_of_jdk_type_same_signature(self):
        m = self.measure({'P.java': 'import java.util.*; class P { public void f(List<String> x) {} }',
                          'Q.java': 'import java.util.List; class Q extends P { public void f(List<String> x) {} }'})
        self.assertEqual(m['P'].nop, 1)
        self.assertEqual(m['Q'].mfa, 0)

    def test_varargs_record_component_is_counted_as_field(self):
        m = self.measure({'Types.java': 'class Foo {} record R(int a, Foo... b) {}'})
        self.assertEqual(m['R'].n_fields, 2)
        self.assertEqual(m['R'].moa, 1)
        self.assertEqual(m['R'].dcc, 1)

    def test_type_parameter_shadows_project_class(self):
        m = self.measure({'Types.java': '''class Result {}
        class P<Result> { private Result r; public void f(Result x) {} }'''})
        self.assertEqual(m['P'].dcc, 0)
        self.assertEqual(m['P'].moa, 0)
