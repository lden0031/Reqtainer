import sys
import json
from src.utils.helpers import format_bytes


def parse_line(line: str):
    import ujson
    data = ujson.loads(line)
    if "bytes_sent" in data:
        data["formatted_size"] = format_bytes(data["bytes_sent"])
    return data


def process_file(file_path: str):
    import dateutil.parser
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            parsed = parse_line(line)
            if "timestamp" in parsed:
                dt = dateutil.parser.parse(parsed["timestamp"])
                parsed["iso_date"] = dt.isoformat()
            print(json.dumps(parsed))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        process_file(sys.argv[1])