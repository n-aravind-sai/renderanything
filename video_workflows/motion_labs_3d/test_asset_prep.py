"""Exercise local inputs, file relocation and the optional Node-based GLB tools."""

import json
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pipeline.asset_prep import GLTF_PREP_SCRIPT, prepare_assets


def triangle_glb():
    """Small untextured glTF 2.0 fixture with a one-unit vertical edge."""
    scene = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": 36}], "bufferViews": [{"buffer": 0, "byteLength": 36}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
    }
    data = json.dumps(scene).encode()
    data += b" " * (-len(data) % 4)
    vertices = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(data) + len(vertices))
            + struct.pack("<I4s", len(data), b"JSON") + data
            + struct.pack("<I4s", len(vertices), b"BIN\0") + vertices)


class AssetPrepTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="test episode ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = SimpleNamespace(work_dir=self.root / "work dir", raw={})

    def test_module_manifest_relocates_without_node_or_source_folder(self):
        source = self.root / "custom module.ts"
        source.write_text("export function build() {}", encoding="utf-8")
        self.job.raw["assets"] = [{"id": "wheel", "ts_module": source.name, "export_name": "build"}]
        with patch("pipeline.asset_prep.subprocess.run") as command:
            manifest = prepare_assets(self.job, self.root, {})
            command.assert_not_called()
        moved = self.root / "relocated"
        shutil.copytree(self.job.work_dir, moved)
        self.assertEqual(json.loads((moved / "assets_manifest.json").read_text()), manifest)
        self.assertEqual(manifest[0]["export_name"], "build")
        self.assertEqual(manifest[0]["ts_module"], "prepped_assets/wheel.ts")
        self.assertEqual((moved / manifest[0]["ts_module"]).read_bytes(), source.read_bytes())

    def test_refuses_output_traversal_and_remote_catalogue_requests(self):
        for spec in ({"id": "../unsafe", "glb_path": "part.glb"}, {"polyfork_id": "remote"}):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                self.job.raw["assets"] = [spec]
                prepare_assets(self.job, self.root, {})

    @unittest.skipUnless(shutil.which("node") and (GLTF_PREP_SCRIPT.parent / "node_modules").is_dir(),
                         "Install the optional GLB tools to exercise the Node transformer")
    def test_transform_resizes_local_glb_and_preserves_portable_attribution(self):
        source = self.root / "original part.glb"
        source.write_bytes(triangle_glb())
        self.job.raw["assets"] = [{"id": "part", "glb_path": source.name,
                                  "height_m": 2, "credit": "Test maker"}]
        item, = prepare_assets(self.job, self.root, {})
        self.assertEqual(item["dims"], [2, 2, 0])
        self.assertEqual(item["triangles"], 1)
        work = self.job.work_dir
        report = json.loads((work / "prepped_assets/part.prep.json").read_text())
        self.assertEqual(report["output"], item["glb_path"])
        self.assertEqual((work / item["glb_path"]).stat().st_size, report["outputBytes"])
        sidecar = json.loads((work / item["sidecar_path"]).read_text())
        self.assertEqual(sidecar["credit"], "Test maker")
        self.assertEqual(sidecar["source"], "raw_assets/part.glb")
        self.assertEqual((work / sidecar["source"]).read_bytes(), triangle_glb())
        self.assertEqual(source.read_bytes(), triangle_glb())


if __name__ == "__main__":
    unittest.main()
