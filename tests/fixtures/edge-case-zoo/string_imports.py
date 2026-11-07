def load_via_string_literals():
    # String literal dynamic imports
    date_mod = importlib_module = __import__("dateutil.parser")
    yaml_mod = importlib.import_module("yaml")
    return date_mod, yaml_mod
