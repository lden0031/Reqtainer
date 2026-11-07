import importlib

MODULE_NAME = "yaml"

def load_dynamic():
    # Variable argument - string literal analysis will not detect "yaml" here
    mod = importlib.import_module(MODULE_NAME)
    return mod.safe_load("key: value")

if __name__ == "__main__":
    result = load_dynamic()
    print("YAML result:", result)
    