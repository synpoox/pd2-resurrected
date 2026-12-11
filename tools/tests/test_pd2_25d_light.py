"""pd2_25d_light (#2324) on synthetic inputs: the survey's counts and verdicts, the mesh and z-fight checks, and (with
PD2R_MXL) MXL's classic light and lamps as the light step uses them."""
import json
import os
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_light as L  # noqa: E402

HID = 1 << 31


class FakeDs:
    """What survey_ds reads of MXL ds1_remap.Ds1: 2 x 1 cells, one wall layer, two floor layers, a shadow layer."""
    width, height, walls, floors, act = 2, 1, 1, 2, 3

    def __init__(self):
        self.objects = [[2, 23, 5, 5, 0], [1, 7, 1, 1, 0], [2, 64, 6, 6, 0]]
        self.layers = [(0x00a00001, HID | 0x00a00001), (16, 15), (0x00107001, 0), (0, HID | 0x01207001), (1, 0)]

    def cells(self, i):
        return self.layers[i]

    def wall_layers(self):
        return [(self.layers[0], self.layers[1])]

    def floor_layers(self):
        return [self.layers[2], self.layers[3]]


class SurveyTests(unittest.TestCase):
    def test_counts_skip_hidden_cells(self):
        r = L.survey_ds(FakeDs())
        self.assertEqual(r["orientations"], {16: 1})
        self.assertEqual(r["classes"], {"lower": 1})
        self.assertEqual((r["floor_cells"], r["shadow_cells"], r["hidden_cells"]), (1, 1, 2))
        self.assertEqual(r["objects"], {"monster": 1, "object": 2})
        self.assertEqual(r["act"], 4)

    def test_every_classic_orientation_has_a_verdict_and_reason(self):
        for o in range(1, 20):
            verdict, reason = L.SUPPORT[o]
            self.assertIn(verdict, ("drawn", "ignored"))
            self.assertTrue(reason)
        self.assertEqual([r[2] for r in L.support_rows({13: 4, 16: 2, 99: 1})], ["ignored", "drawn", "ignored"])


LIFTS = {"lower": (0.01, 0.034), "floor": 0.04, "skirt": 0.06}
UP = [(0.0, 1.0, 0.0)] * 3


class MeshTests(unittest.TestCase):
    FLAT = [(0, 1, 2)]

    def flat(self, y):
        # wound counter-clockwise seen from above: the face normal points up, toward the camera
        return [(0.0, y, 0.0), (0.0, y, 1.0), (1.0, y, 0.0)]

    def test_lower_wall_at_its_lift_passes(self):
        self.assertEqual(L.check_mesh("lower", self.flat(0.02), self.FLAT, LIFTS, UP), [])

    def test_depth_problems_are_named(self):
        self.assertIn("lift", L.check_mesh("lower", self.flat(0.05), self.FLAT, LIFTS, UP)[0])
        self.assertIn("floor art", L.check_mesh("rock", self.flat(0.07), self.FLAT, LIFTS, UP)[0])
        self.assertEqual(L.check_mesh("rock", self.flat(0.05), self.FLAT, LIFTS, UP), [])   # second floor layer
        self.assertIn("roof", L.check_mesh("roof", self.flat(0.0), self.FLAT, LIFTS, UP)[0])

    def test_back_faces_and_bad_normals_are_found(self):
        back = L.check_mesh("lower", self.flat(0.02), [(0, 2, 1)], LIFTS, UP)
        self.assertTrue(any("away from the camera" in p for p in back))
        bad = L.check_mesh("lower", self.flat(0.02), self.FLAT, LIFTS, [(0.0, -1.0, 0.0)] * 3)
        self.assertTrue(any("shading normals" in p for p in bad))

    def test_model_class(self):
        for path, cls in (("data/hd/env/model/pd2r25d/wallsprite/t/g/lower_16_1_0.model", "lower"),
                          ("data/hd/env/model/pd2r25d/wallsprite/t/g/wallv2_1_0_3.model", "wall"),
                          ("data/hd/env/model/pd2r25d/wallsprite/m/map/rock_0_1.model", "rock"),
                          ("data/hd/env/model/x/torch.model", "other")):
            self.assertEqual(L.model_class(path), cls)


def ent(name, model, x, y=0.0, z=0.0):
    return {"name": name, "components": [
        {"type": "TransformDefinitionComponent", "position": {"x": x, "y": y, "z": z}},
        {"type": "ModelDefinitionComponent", "filename": model}]}


class ZFightTests(unittest.TestCase):
    def test_two_flat_pieces_at_one_place_fight(self):
        classes = {"a.model": "lower", "b.model": "lower", "w.model": "wall"}
        ents = [ent("p", "a.model", 10), ent("q", "b.model", 10), ent("r", "a.model", 20),
                ent("s", "w.model", 10), ent("t", "w.model", 10)]
        self.assertEqual(L.zfight(ents, classes), [("p", "q")])

    def test_duplicate_ids_are_found(self):
        self.assertEqual(L.duplicate_ids({"entities": [{"id": 1}, {"id": 2}, {"id": 1}]}), [1])
        self.assertEqual(L.duplicate_ids({"entities": [{"id": 1}, {"id": 2}]}), [])


LEVELS = Path(__file__).resolve().parents[2] / "files/data/global/excel/levels.txt"
NATIVE_MAPS = range(171, 224)   # the native map rows (#2353)
KNOWN_25D = (170, 171)          # the 2.5D builds so far: UberDiabloLvl (#2324), Ruined Cistern (#2390)


def map_ambients() -> dict:
    """{level id: (Intensity, Red, Green, Blue)} of every native map row and 2.5D level; each must have a fixed ambient."""
    import csv
    with LEVELS.open(encoding="latin-1", newline="") as f:
        rows = {int(r["Id"]): r for r in csv.DictReader(f, delimiter="	") if (r.get("Id") or "").isdigit()}
    ids = set(NATIVE_MAPS) | set(KNOWN_25D)
    out = {i: tuple(int(rows[i][k] or 0) for k in ("Intensity", "Red", "Green", "Blue")) for i in sorted(ids)}
    dark = [i for i, a in out.items() if a[0] <= 0]
    if dark:
        raise AssertionError(f"levels.txt rows with Intensity 0 (no fixed ambient): {dark}")
    return out


DARK_VIS = {"entities": [{"name": "vis_data", "components": [
    {"type": "VisualDataComponent", "playerUnitLightPower": 2125.0, "playerUnitLightDistanceScaler": 1.333,
     "playerUnitLightAttenuation": 5.5}]}]}   # act2_sewer's day file: no key light


class FakeSpriteScene:
    """MXL sprite_scene as stock_rule reads it, for CI (no MXL): no stock key light, MXL's key 250 per linear unit."""
    @staticmethod
    def key_power(vis):
        return 0.0

    @staticmethod
    def classic_light(ambient):
        return {"power": 250.0 * L.linear_top(ambient)}


class KeyLightFloorTests(unittest.TestCase):
    def test_stock_rule_lights_every_map_level_without_a_stock_key_light(self):
        from unittest import mock
        with mock.patch.dict(sys.modules, {"sprite_scene": FakeSpriteScene}):
            for level, a in map_ambients().items():
                power = FakeSpriteScene.classic_light(a)["power"] * L.stock_rule(DARK_VIS, a, (8, 255, 255, 255))["gain"]
                self.assertGreater(power, 0, level)
                L.check_key(level, power, a)

    def test_a_dim_stock_key_light_takes_the_row_too(self):
        from unittest import mock

        class Dim(FakeSpriteScene):
            key_power = staticmethod(lambda vis: 2.0)   # act4_lava's day key light (#2330)
        a = (120, 255, 230, 230)
        with mock.patch.dict(sys.modules, {"sprite_scene": Dim}):
            power = Dim.classic_light(a)["power"] * L.stock_rule(DARK_VIS, a, a)["gain"]
        self.assertAlmostEqual(power, L.row_key(a), places=3)
        L.check_key(194, power, a)

    def test_a_row_without_a_fixed_ambient_is_not_dropped(self):
        global KNOWN_25D
        old, KNOWN_25D = KNOWN_25D, (137,)   # ColossalSummit: Intensity 0
        try:
            with self.assertRaises(AssertionError):
                map_ambients()
        finally:
            KNOWN_25D = old

    def test_every_map_level_gets_a_key_light_in_line_with_its_row(self):
        amb = map_ambients()
        self.assertIn(171, amb)
        for level, a in amb.items():
            power = L.row_key(a)
            self.assertGreater(power, 0, level)
            L.check_key(level, power, a)      # the no-stock-key fallback passes its own floor
        # 171 (80, 255, 255, 220) is lit at the reference's scale, not the stock sewer's 0
        self.assertAlmostEqual(L.row_key(amb[171]), 25.0 * (80 / 140) ** 2.2, places=3)
        self.assertAlmostEqual(L.row_key(L.REF_KEY[1]), 25.0)

    def test_a_dark_key_light_fails_the_build(self):
        a = (80, 255, 255, 220)
        for power in (0.0, -1.0, L.row_key(a) * L.MIN_SHARE * 0.99):
            with self.assertRaises(SystemExit):
                L.check_key(171, power, a)
        L.check_key(171, L.row_key(a) * L.MIN_SHARE, a)


class GainOverrideTests(unittest.TestCase):
    """#2944: the per-map key-light gain table."""
    def table(self, text):
        import tempfile
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "o.tsv"
        p.write_text(text, encoding="utf-8")
        return p

    def rule(self):
        with mock.patch.dict(sys.modules, {"sprite_scene": FakeSpriteScene}):
            return L.stock_rule(DARK_VIS, (140, 255, 255, 255), (8, 255, 255, 255))

    def test_the_committed_table_parses(self):
        self.assertIsInstance(L.read_overrides(), dict)

    def test_rows_comments_and_blank_lines(self):
        p = self.table("# note\nmap\tgain\n\narcanemap\t1.5\n# arcanemap2\t9\nashenplains1\t0.25\n")
        self.assertEqual(L.read_overrides(p), {"arcanemap": 1.5, "ashenplains1": 0.25})

    def test_bad_rows_are_rejected_with_their_line(self):
        bad = {"arcanemap\n": "header", "map\tgain\narcanemap\n": ":2: want map<TAB>gain",
               "map\tgain\narcanemap\t1\textra\n": ":2: want", "map\tgain\narcanemap\tbright\n": ":2: want",
               "map\tgain\narcanemap\t0\n": "above 0", "map\tgain\narcanemap\t-1\n": "above 0",
               "map\tgain\narcanemap\tnan\n": "above 0", "map\tgain\narcanemap\tinf\n": "above 0",
               "map\tgain\narcanemap.ds1\t1\n": "bad map name", "map\tgain\n arcanemap\t1\n": "bad map name",
               "map\tgain\n\t1\n": "bad map name", "map\tgain\na\t1\na\t2\n": ":3: a has a second row", "": "header"}
        for text, msg in bad.items():
            with self.subTest(text=text), self.assertRaises(L.LightError) as e:
                L.read_overrides(self.table(text))
            self.assertIn(msg, str(e.exception.code))

    def test_a_map_with_a_row_takes_its_gain(self):
        rule = self.rule()
        new = L.with_override(rule, "arcanemap", self.table("map\tgain\narcanemap\t1.75\n"))
        self.assertEqual(new, {**rule, "gain": 1.75})
        self.assertNotEqual(rule["gain"], 1.75)

    def test_a_map_without_a_row_keeps_its_light_byte_for_byte(self):
        before = json.dumps(self.rule(), sort_keys=True).encode()
        for table in ("map\tgain\n", "map\tgain\narcanemap\t1.75\n"):
            after = json.dumps(L.with_override(self.rule(), "ashenplains1", self.table(table)), sort_keys=True).encode()
            self.assertEqual(after, before)


class StockFillTests(unittest.TestCase):
    """#2944: the stock sky fill and a key light that points down."""
    BAAL = {"x": -0.0, "y": 0.9238795, "z": 0.382683426, "w": 0.0}   # expansion_baallair_throneroom_day: up

    def vis(self, orientation):
        return {"entities": [
            {"name": "vis_data", "components": [{**DARK_VIS["entities"][0]["components"][0], "iblIntensity": 0.95}]},
            {"name": L.KEY_LIGHT, "components": [{"type": "DirectionalLightDefinitionComponent", "power": 0.0},
                                                 {"type": "TransformDefinitionComponent", "orientation": dict(orientation)}]}]}

    def test_the_rule_keeps_the_stock_fill(self):
        with mock.patch.dict(sys.modules, {"sprite_scene": FakeSpriteScene}):
            self.assertEqual(L.stock_rule(self.vis(self.BAAL), (115, 230, 255, 200), None)["ibl"], 0.95)
            self.assertEqual(L.stock_rule(DARK_VIS, (35, 230, 255, 230), None)["ibl"], 0.0)   # a file without one

    def test_a_key_light_that_points_up_is_turned_down(self):
        vis = self.vis(self.BAAL)
        self.assertTrue(L.key_down(vis))
        self.assertEqual(vis["entities"][1]["components"][1]["orientation"], L.REF_KEY_ORIENTATION)
        x, y, z, w = (L.REF_KEY_ORIENTATION[k] for k in "xyzw")
        self.assertAlmostEqual(2 * (y * z - w * x), -0.7071, places=3)   # REF_KEY's own: down at 45 degrees

    def test_a_key_light_that_points_down_is_kept(self):
        down = {"x": -0.378, "y": 0.313, "z": -0.138, "w": -0.86}   # act1_outdoors_day
        vis = self.vis(down)
        before = json.dumps(vis, sort_keys=True)
        self.assertFalse(L.key_down(vis))
        self.assertEqual(json.dumps(vis, sort_keys=True), before)


@unittest.skipUnless(os.environ.get("PD2R_MXL"), "trusted-tier: set PD2R_MXL to an MXL2012-D2R checkout")
class MxlLightTests(unittest.TestCase):
    def setUp(self):
        L.mxl_path(os.environ["PD2R_MXL"])

    def test_pd2_level_137_ambient(self):
        import sprite_scene as ss
        rows = [{"Id": "137", "Intensity": "140", "Red": "255", "Green": "255", "Blue": "255"}]
        lit = ss.classic_light(ss.level_ambient(rows, [137]))
        self.assertEqual(lit["key"], (1.0, 1.0, 1.0))
        self.assertAlmostEqual(lit["power"], 250.0 * (140 / 255) ** 2.2, places=3)
        self.assertEqual((lit["player"], lit["reach"], lit["attenuation"], lit["ibl"]), (3500.0, 4.5, 5.5, 0.0))

    def test_lamps_become_point_lights_once(self):
        import sprite_scene as ss
        chunk = dict(ent("mxc_0_0", "data/hd/env/model/pd2r25d/wallsprite/m/m/rock_0_0.model", 0), id=ss.ID_BASE)
        wall = dict(ent("mxt_0_0_0", "data/hd/env/model/pd2r25d/wallsprite/t/g/wall_1_0_0.model", 0), id=ss.ID_BASE + 1)
        scene = {"entities": [chunk, wall]}
        added = L.add_lamps(scene, [(55, 33, 17, (255, 255, 255)), (22, 7, 6, (255, 100, 100))])
        self.assertEqual(len(scene["entities"]), 4)          # the stage's own pieces stay
        self.assertEqual(L.duplicate_ids(scene), [])          # lamp ids start past the mxt_/mxc_ ids
        self.assertEqual([e["id"] for e in added], [ss.ID_BASE + 2, ss.ID_BASE + 3])
        light = next(c for c in added[1]["components"] if c["type"] == "PointLightDefinitionComponent")
        self.assertEqual(light["color"]["x"], 1.0)
        self.assertLess(light["color"]["y"], 0.2)             # (100 / 255) ** 2.2 in linear
        with self.assertRaises(SystemExit):
            L.add_lamps(scene, [(1, 1, 1, (1, 1, 1))])

    # D2R 93847 data/hd/env/preset/act4/fort/fortress.json, entity act4_fort_accent_fireplace_ambeint_point01_01
    STOCK_LIGHT = {"type": "PointLightDefinitionComponent", "name": "", "color": {"x": 1.0, "y": 0.3529412, "z": 0.0},
                   "power": 3500.0, "radius": 35.0, "attenuation": 4.0, "lightMask": 1, "isLocalLight": False,
                   "diffuseContribution": 1.0, "specularContribution": 1.0}
    STOCK_TRANSFORM = {"type", "name", "position", "orientation", "scale", "inheritOnlyPosition"}

    def test_lamp_entity_matches_the_stock_point_light(self):
        e = L.add_lamps({"entities": []}, [(98, 48, 8, (255, 100, 100))])[0]
        t, p = e["components"]
        self.assertEqual((e["type"], len(e["components"])), ("Entity", 2))
        self.assertEqual(set(t), self.STOCK_TRANSFORM)
        self.assertEqual(t["type"], "TransformDefinitionComponent")
        self.assertEqual(set(p), set(self.STOCK_LIGHT))
        for k in ("type", "power", "attenuation", "lightMask", "isLocalLight", "diffuseContribution"):
            self.assertEqual(p[k], self.STOCK_LIGHT[k], k)
        self.assertEqual(set(p["color"]), {"x", "y", "z"})
        self.assertEqual((t["position"]["x"], t["position"]["z"]), (98 * 2 + 1.0, 48 * 2 + 1.0))   # 2 world units a sub-tile
        self.assertTrue(10 <= p["radius"] <= 1000)          # the stock presets' radius range

    def test_stock_rule_keeps_the_stock_light_for_the_same_ambient(self):
        import sprite_scene as ss
        vis = {"entities": [
            {"name": "vis_data", "components": [{"type": "VisualDataComponent", "playerUnitLightPower": 2125.0,
                                                  "playerUnitLightDistanceScaler": 1.333, "playerUnitLightAttenuation": 5.5}]},
            {"name": ss.KEY_LIGHT, "components": [{"type": "DirectionalLightDefinitionComponent", "power": 25.0}]}]}
        rule = L.stock_rule(vis, (140, 255, 255, 255), (140, 255, 255, 255))
        self.assertEqual((rule["player"], rule["reach"], rule["attenuation"], rule["spec"]), (2125.0, 1.333, 5.5, 0.0))
        self.assertAlmostEqual(ss.classic_light((140, 255, 255, 255))["power"] * rule["gain"], 25.0, places=3)


    def test_no_stock_key_light_takes_the_row_for_every_map_level(self):
        import sprite_scene as ss
        for level, a in map_ambients().items():
            power = ss.classic_light(a)["power"] * L.stock_rule(DARK_VIS, a, (8, 255, 255, 255))["gain"]
            self.assertAlmostEqual(power, L.row_key(a), delta=1e-3 * L.row_key(a) + 1e-6)
            L.check_key(level, power, a)

    def test_a_stock_key_light_keeps_its_scale(self):
        import sprite_scene as ss
        vis = {"entities": [
            {"name": "vis_data", "components": [{"type": "VisualDataComponent", "playerUnitLightPower": 2125.0,
                                                  "playerUnitLightDistanceScaler": 1.333, "playerUnitLightAttenuation": 5.5}]},
            {"name": ss.KEY_LIGHT, "components": [{"type": "DirectionalLightDefinitionComponent", "power": 25.0}]}]}
        self.assertEqual(L.stock_rule(vis, (140, 255, 255, 255), (140, 255, 255, 255))["gain"], 0.37403)   # #2324's


if __name__ == "__main__":
    unittest.main()
