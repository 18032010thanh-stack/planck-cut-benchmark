"""Shared authored curve row conventions; no V01 drawings or timing."""
def shape(name, path, color, layer, group="body", width=0.0):
    return {"name": name, "path": path, "color": color, "layer": layer,
            "group": group, "outline_width": width, "stroke": False}


def stroke(name, path, layer, group="head", width=1.5):
    return {"name": name, "path": path, "color": "ink", "layer": layer,
            "group": group, "outline_width": width, "stroke": True}

