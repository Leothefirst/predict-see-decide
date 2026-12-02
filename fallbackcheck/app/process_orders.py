"""Process exported records in batches and print a short summary."""
import math

SOURCE = "orders"
BATCH_SIZE = 100
RECORD_COUNT = 250  # stand-in for reading the export


def process(source, batch_size):
    batches = math.ceil(RECORD_COUNT / batch_size)
    print(f"Processed {RECORD_COUNT} records from '{source}' in {batches} batches (batch_size={batch_size})")


if __name__ == "__main__":
    process(SOURCE, BATCH_SIZE)
