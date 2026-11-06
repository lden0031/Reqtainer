import os
import time
from media_transcoder.convert import resize_image
from media_transcoder.loader import load_plugin


def process_queue():
    print("Initializing worker...")
    plugin = load_plugin("image")
    print(f"Loaded plugin module: {plugin.__name__}")
    
    # Process mock task
    input_file = os.getenv("INPUT_FILE", "input.png")
    if os.path.exists(input_file):
        resize_image(input_file, "thumb.png", (128, 128))
    print("Worker loop finished batch cycle.")


if __name__ == "__main__":
    process_queue()