"""Local PyCharm and terminal entry point. Requires no cloud or GRID access."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent


def server(port):
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT / "web"))
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def check():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or not result.testsRun:
        raise SystemExit("Verification incomplete. Check the failures or install zstd for the compressed fixture.")
    if shutil.which("node"):
        subprocess.run(["node", "--check", str(ROOT / "web/app.js")], check=True)
    else:
        print("Node unavailable. Optional JavaScript syntax check omitted.")
    print("Offline verification passed.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["check", "serve", "demo"], default="check")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.command != "serve":
        check()
    if args.command != "check":
        with server(args.port) as httpd:
            print(f"Open http://127.0.0.1:{httpd.server_port}/   (Ctrl+C to stop)", flush=True)
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
