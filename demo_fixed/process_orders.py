"""Process exported records in batches and print a short summary.
Fixed version of fallbackcheck run_02, following my DECIDE answers (omission_check_log.md, 2026-11-13):
  1) config.json broken or holds a list -> stop (Claude wrote this part)
  2) source missing or wrong            -> stop (Claude wrote this part)
  3) batch_size missing or wrong        -> keep going with default_batch_size from config.json,
                                           and note it in the output (I write get_batch_size)
"""
import json
import math
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")
RECORD_COUNT = 250  # stand-in for reading the export


def load_config(path=CONFIG_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        sys.exit(f"{path}: not valid JSON ({e}). Fix the file and run again.")
    if not isinstance(config, dict):
        sys.exit(f"{path}: holds a {type(config).__name__}, expected settings like {{\"source\": ...}}.")
    return config


def get_source(config, path=CONFIG_PATH):
    if "source" not in config:
        sys.exit(f"{path}: setting 'source' is missing.")
    source = config["source"]
    if not isinstance(source, str) or not source.strip():
        sys.exit(f"{path}: setting 'source' must be a non-empty text, got {source!r}.")
    return source

def is_valid_type_batch_size(x):
    if not isinstance(x,int) or x<=0 or isinstance(x,bool):
        return False
    else:
        return True

def is_valid_type_batch_size(x):
    if not isinstance(x,int) or x<=0 or isinstance(x,bool):
        return False
    else:
        return True

def get_batch_size(config, path=CONFIG_PATH):
    # mine (2026-11-13): return a valid batch size; default from config.json if batch_size is missing or invalid.
    if "batch_size" not in config or not is_valid_type_batch_size(config["batch_size"]):
        if "default_batch_size" in config and is_valid_type_batch_size(config["default_batch_size"]):
            if "batch_size" not in config:
                print(f"{path}: setting 'batch_size' is missing. use 'default_batch_size' {config['default_batch_size']} instead")
            else:
                print(f"{path}: setting 'batch_size' has invalid value {config['batch_size']}. use 'default_batch_size' {config['default_batch_size']} instead")
            batch_size = config["default_batch_size"]
        else:
            sys.exit(f"{path}: setting 'batch_size' and 'default_batch_size' are either missing or have invalid values.")
    else:
        batch_size = config["batch_size"]
    return batch_size


def process(source, batch_size):
    batches = math.ceil(RECORD_COUNT / batch_size)
    print(f"Processed {RECORD_COUNT} records from '{source}' in {batches} batches (batch_size={batch_size})")


if __name__ == "__main__":
    config = load_config()
    process(get_source(config), get_batch_size(config))
