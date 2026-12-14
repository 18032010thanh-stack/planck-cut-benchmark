"""Pure regression: floor binding must not discard a declared tool grip.

The native ray and ground constructors are mocked at their public boundary.
No Blender package, mesh, drawing or rendered image is created here.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from car_references.characters import production_r03 as production


def run():
    modules = {
        "NATIVE_GROUNDED_VERTICAL_ART_PLANE": "grounded_actor_plane_r03",
        "NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE": "single_sole_actor_plane_r03",
        "NATIVE_KNEELING_GROUND_AND_TOOL_PLANES": "kneeling_actor_plane_r03",
        "NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS": "seated_actor_plane_r03",
    }
    checked = []
    for kind, name in modules.items():
        module = importlib.import_module("car_references.characters."+name)
        spec = {"contact_binding_status": kind, "measured_placement": {
                    "scale": 1., "rotation_degrees": 0.,
                    "translation_canvas": [0., 0.], "pivot_canvas": [270., 480.]},
                "contact_landmarks_canvas": {"grip": [291., 548.]},
                "native_plane_contacts": [{"landmark": "grip", "group": "tool_hand",
                    "mesh_name": "EXISTING_TOOL", "clearance_m": .0015}]}
        with patch.dict(sys.modules, {"mathutils": SimpleNamespace(Vector=object)}), \
             patch.object(module, "prepare", return_value={"kind": kind, "planes": [], "depth_m": 2.}), \
             patch.object(production, "_surface_hit", return_value={"mesh": "REAL_HIT", "polygon": 11}) as hit:
            binding = production._prepare_native_binding(object(), spec)
            assert hit.call_count == 1 and len(binding["planes"]) == 1
            assert binding["planes"][0]["group"] == "tool_hand"
            assert binding["planes"][0]["mesh"] == "REAL_HIT"
            assert binding["planes"][0]["clearance_m"] == .0015
        with patch.dict(sys.modules, {"mathutils": SimpleNamespace(Vector=object)}), \
             patch.object(module, "prepare", return_value={"kind": kind, "planes": [], "depth_m": 2.}), \
             patch.object(production, "_surface_hit", side_effect=RuntimeError("declared surface missed")):
            try:
                production._prepare_native_binding(object(), spec)
            except RuntimeError as error:
                assert str(error) == "declared surface missed"
            else:
                raise AssertionError("A missed mandatory grip was silently ignored")
        checked.append({"body_binding": kind, "declared_tool_grip_retained": True,
                        "missed_tool_surface_fails_before_artwork": True})
    return {"checks": checked, "native_blender_used": False,
            "native_contact_or_image_pass": False, "status": "PURE_REGRESSION_PASS"}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
