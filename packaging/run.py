"""Entry point for the portable desktop distribution."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / ".deps")]
os.environ.setdefault("SSL_CERT_FILE", str(ROOT / ".deps/certifi/cacert.pem"))

if __name__ == "__main__":
    from triz_dss.main import main

    raise SystemExit(main())
