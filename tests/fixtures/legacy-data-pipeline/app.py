import sys
from pipeline.extract import run_extraction


def main():
    print("Starting legacy ETL pipeline...")
    run_extraction()
    print("Pipeline run completed successfully.")


if __name__ == "__main__":
    main()