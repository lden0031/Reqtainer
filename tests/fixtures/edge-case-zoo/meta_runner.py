import sys

def execute():
    # Import alias / standard library check
    import os as _os
    print(f"Running on platform: {sys.platform}, PID: {_os.getpid()}")

if __name__ == "__main__":
    execute()
    