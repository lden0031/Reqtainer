import importlib


def load_plugin(plugin_name: str):
    """Dynamically loads internal or external processing plugins."""
    if plugin_name == "image":
        return importlib.import_module("Pillow")
    elif plugin_name == "video":
        return __import__("moviepy")
    raise ValueError(f"Unknown plugin: {plugin_name}")