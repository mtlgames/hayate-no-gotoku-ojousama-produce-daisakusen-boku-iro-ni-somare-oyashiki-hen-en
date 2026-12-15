"""Phase 4 gate: extraction roundtrip, full text coverage and script/ files in step."""
import sys

from extract import main

if __name__ == "__main__":
    sys.exit(main(["verify"]))
