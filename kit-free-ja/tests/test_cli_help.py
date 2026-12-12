"""全 CLI 道具の --help と各サブコマンドの --help が、無料版のフォルダの中から落ちずに動く（起動時の登録ミスの再発防止）。"""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args):
    return subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True, timeout=60)


def subcommands(text):
    m = re.search(r"\{([a-z0-9_,\-]+)\}", text)
    return m.group(1).split(",") if m else []


class CliHelpTest(unittest.TestCase):
    def test_every_tool_and_subcommand_help(self):
        n = 0
        for f in sorted(os.listdir(os.path.join(ROOT, "tools"))):
            if not f.endswith(".py") or f == "common.py":
                continue
            r = run([f"tools/{f}", "--help"])
            self.assertEqual(r.returncode, 0, f"{f} --help: {r.stderr}")
            n += 1
            for sc in subcommands(r.stdout):
                r2 = run([f"tools/{f}", sc, "--help"])
                self.assertEqual(r2.returncode, 0, f"{f} {sc} --help: {r2.stderr}")
                n += 1
        self.assertGreater(n, 2)


if __name__ == "__main__":
    unittest.main()
