import argparse
import subprocess
import sys


def run(command):
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description="Run the local schema discovery pipeline.")
    parser.add_argument("--pages", type=int, default=30, help="Number of pages to extract and analyze.")
    parser.add_argument("--sample-target", type=int, default=80, help="Target sample size for discovery.")
    parser.add_argument("--pdf", default="input/Dien Bien Phu.pdf", help="PDF path.")
    args = parser.parse_args()

    py = sys.executable
    run([py, "scripts/extract_pages.py", "--pdf", args.pdf, "--pages", str(args.pages)])
    run([py, "scripts/index_pages.py"])
    run([py, "scripts/sample_pages.py", "--target", str(args.sample_target)])
    run([py, "scripts/propose_schema.py"])
    run([py, "scripts/validate_schema.py"])
    run([py, "scripts/extract_triples.py"])
    run([py, "scripts/export_ttl.py"])


if __name__ == "__main__":
    main()
