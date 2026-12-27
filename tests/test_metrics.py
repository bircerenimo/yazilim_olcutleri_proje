"""Çıkarıcının ürettiği metrikler, elle hesaplanmış değerlerle karşılaştırılır.

Beklenen değerlerin nasıl bulunduğu her testin yanında kısaca yazılıdır. Örnek
projeler tests/fixtures altındadır.
"""
import unittest
from pathlib import Path

from qmood.javaparse import parse_errors, parse_tree
from qmood.metrics import compute, design_properties

FIX = Path(__file__).parent / "fixtures"


def by_name(classes):
    return {c.fqn: c for c in classes}


class ShapesFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.types = parse_tree(FIX / "shapes")
        cls.classes = compute(cls.types)
        cls.m = by_name(cls.classes)
        cls.dp = design_properties(cls.classes)

    def test_no_syntax_errors(self):
        self.assertEqual(parse_errors(FIX / "shapes"), [])

    def test_type_inventory(self):
        # Anonim sınıf (Canvas.add içindeki Runnable) ve yerel sınıf (Canvas.reset içindeki Local) sayılmaz.
        self.assertEqual(
            sorted(self.m),
            ["demo.Base", "demo.Canvas", "demo.Canvas.Layer", "demo.Circle",
             "demo.Color", "demo.Point", "demo.Shape", "demo.Square"],
        )
        kinds = {c.fqn: c.kind for c in self.classes}
        self.assertEqual(kinds["demo.Shape"], "interface")
        self.assertEqual(kinds["demo.Color"], "enum")
        self.assertEqual(kinds["demo.Point"], "record")

    def test_inheritance(self):
        # Circle -> Base -> Shape: iki ata, extends zinciri derinliği 1
        self.assertEqual(self.m["demo.Circle"].ana, 2)
        self.assertEqual(self.m["demo.Circle"].dit, 1)
        self.assertEqual(self.m["demo.Base"].ana, 1)
        self.assertEqual(self.m["demo.Base"].dit, 0)
        self.assertEqual(self.m["demo.Base"].n_children, 2)
        self.assertEqual(self.m["demo.Shape"].n_children, 1)

    def test_encapsulation_dam(self):
        # Base: name (protected), id (private), MAX (public) -> 2/3
        self.assertAlmostEqual(self.m["demo.Base"].dam, 2 / 3)
        # Canvas: shapes, main (private), count (paket) -> 2/3
        self.assertAlmostEqual(self.m["demo.Canvas"].dam, 2 / 3)
        # Record bileşenleri private alan sayılır
        self.assertEqual(self.m["demo.Point"].n_fields, 2)
        self.assertEqual(self.m["demo.Point"].dam, 1.0)
        # Enum sabitleri alan sayılmaz; yalnızca code alanı var
        self.assertEqual(self.m["demo.Color"].n_fields, 1)
        # Alanı olmayan arayüzde DAM tanımsız
        self.assertIsNone(self.m["demo.Shape"].dam)

    def test_coupling_dcc_and_composition_moa(self):
        # Canvas alanları: Shape (List<Shape> içinde), Circle; parametreler: Shape, Color
        self.assertEqual(self.m["demo.Canvas"].dcc, 3)
        self.assertEqual(self.m["demo.Canvas"].moa, 2)
        # Layer: Map<String, Square> -> yalnızca Square proje sınıfı
        self.assertEqual(self.m["demo.Canvas.Layer"].dcc, 1)
        self.assertEqual(self.m["demo.Canvas.Layer"].moa, 1)
        # Circle.scale(double, Circle): sınıfın kendisine bağımlılık sayılmaz
        self.assertEqual(self.m["demo.Circle"].dcc, 0)

    def test_cohesion_cam(self):
        # Canvas: {Shape}, {Shape, Color}, {} -> (1 + 2 + 0) / (3 * 2) = 0.5
        self.assertAlmostEqual(self.m["demo.Canvas"].cam, 0.5)
        # Circle: area() {}, scale {double, Circle} -> 2 / (2 * 2) = 0.5
        self.assertAlmostEqual(self.m["demo.Circle"].cam, 0.5)
        # Point: dist(Point) -> 1 / (1 * 1) = 1
        self.assertAlmostEqual(self.m["demo.Point"].cam, 1.0)
        # Hiç parametresi olmayan sınıfta tanımsız
        self.assertIsNone(self.m["demo.Square"].cam)

    def test_inheritance_mfa(self):
        # Base: Shape'ten area, label (unit statik, kalıtılmaz); area yeniden tanımlı -> 1 / (1 + 3)
        self.assertAlmostEqual(self.m["demo.Base"].mfa, 0.25)
        # Circle: kalıtılabilir {area, getName, label}, kendi {area, scale} -> 2 / (2 + 2)
        self.assertAlmostEqual(self.m["demo.Circle"].mfa, 0.5)
        # Square: kalıtılabilir {area, getName, label}, kendi {area, label} -> 1 / (1 + 2)
        self.assertAlmostEqual(self.m["demo.Square"].mfa, 1 / 3)
        # Atası ve metodu olmayan sınıfta tanımsız
        self.assertIsNone(self.m["demo.Canvas.Layer"].mfa)

    def test_polymorphism_nop(self):
        # Shape: area (soyut) + label (Square'de yeniden tanımlı); unit statik
        self.assertEqual(self.m["demo.Shape"].nop, 2)
        # Base: yalnızca soyut area; getName yeniden tanımlanmıyor, secret private
        self.assertEqual(self.m["demo.Base"].nop, 1)
        self.assertEqual(self.m["demo.Circle"].nop, 0)

    def test_size_cis_nom(self):
        # Yapıcılar NOM ve CIS'e katılmaz; ayrı alanda tutulur
        self.assertEqual(self.m["demo.Circle"].nom, 2)
        self.assertEqual(self.m["demo.Circle"].nom_with_ctors, 3)
        self.assertEqual(self.m["demo.Base"].cis, 2)
        # Arayüz metotları varsayılan olarak public
        self.assertEqual(self.m["demo.Shape"].cis, 3)
        self.assertEqual(self.m["demo.Canvas"].cis, 2)
        self.assertEqual(self.m["demo.Point"].nom_with_ctors, 2)

    def test_design_properties(self):
        dp = self.dp
        self.assertEqual(dp["DSC"], 8)
        self.assertEqual(dp["NOH"], 1)  # tek kök: Shape
        self.assertAlmostEqual(dp["ANA"], 5 / 8)
        self.assertAlmostEqual(dp["DAM"], 19 / 21)
        self.assertAlmostEqual(dp["DCC"], 4 / 8)
        self.assertAlmostEqual(dp["CAM"], 2 / 3)
        self.assertAlmostEqual(dp["MOA"], 3 / 8)
        self.assertAlmostEqual(dp["MFA"], (0.25 + 0.5 + 1 / 3) / 7)
        self.assertAlmostEqual(dp["NOP"], 3 / 8)
        self.assertAlmostEqual(dp["CIS"], 13 / 8)
        self.assertAlmostEqual(dp["NOM"], 15 / 8)


class ImportResolution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = by_name(compute(parse_tree(FIX / "imports")))

    def test_single_import_nested_and_qualified(self):
        user = self.m["b.User"]
        # Model, Model.Inner, a.Model, List<Model> çözülür; Unknown proje dışı
        self.assertEqual(user.moa, 4)
        self.assertEqual(user.dcc, 2)

    def test_wildcard_import_and_superclass(self):
        wild = self.m["b.Wild"]
        self.assertEqual(wild.ana, 1)
        self.assertEqual(wild.dit, 1)
        self.assertEqual(wild.dcc, 1)


class InheritedMemberTypes(unittest.TestCase):
    """Üst türden kalıtılan iç türlere yapılan başvurular (JLS 8.5) çözülmelidir."""

    @classmethod
    def setUpClass(cls):
        cls.m = by_name(compute(parse_tree(FIX / "inherited")))

    def test_superclass_inherited_from_supertype(self):
        # Started.StartedBuilder extends Builder; Builder, Started'ın üst türü Event'in iç sınıfı.
        b = self.m["ev.Started.StartedBuilder"]
        self.assertEqual(b.ana, 1)
        self.assertEqual(b.dit, 1)
        # Kalıtılabilir {build, tag}, kendi {build} -> 1 / (1 + 1)
        self.assertAlmostEqual(b.mfa, 0.5)

    def test_field_type_inherited_from_supertype(self):
        # DefaultStarted implements Started; StartedBuilder, Started'ın iç sınıfı.
        d = self.m["ev.DefaultStarted"]
        self.assertEqual(d.moa, 1)
        self.assertEqual(d.dcc, 1)

    def test_hierarchies(self):
        # Kökler: Event (alt türü Started) ve Event.Builder (alt türü StartedBuilder)
        self.assertEqual(design_properties(list(self.m.values()))["NOH"], 2)


class AnnotationMembers(unittest.TestCase):
    def test_annotation_not_counted_but_nested_class_is(self):
        # @interface Marker sayılmaz; içinde tanımlanan Util sınıfı tasarımın parçasıdır.
        m = by_name(compute(parse_tree(FIX / "annotation")))
        self.assertEqual(sorted(m), ["ann.Marker.Util"])
        self.assertEqual(m["ann.Marker.Util"].nom, 1)


if __name__ == "__main__":
    unittest.main()
