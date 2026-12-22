import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import yaml

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))


def simulate(expected):
    import ci_check

    item = dict(id=37, amount=125, category="food", type="expense", date="2026-01-01")
    replies = [{}, {"access_token": "test"}, {"id": 37}, item]
    with patch.object(ci_check, "request", side_effect=replies):
        ci_check.check(expected)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        simulate(int(sys.argv[1]))
    else:
        for path, names in [
            ("ci-db.yml", ["db"]),
            ("docker-compose.yml", ["db", "api", "web"]),
            (".github/workflows/module8.yml", ["verify", "images"]),
        ]:
            config = yaml.safe_load((root / path).read_text(encoding="utf-8"))
            entries = config.get("services", config.get("jobs"))
            assert set(entries) == set(names)
            if "images" in entries:
                assert entries["images"]["needs"] == "verify"
            print(path, list(entries))
        for amount, code in [(125, 0), (126, 1), (125, 0)]:
            run = subprocess.run(
                [sys.executable, __file__, str(amount)], capture_output=True, text=True
            )
            result = (run.stderr or run.stdout).strip().splitlines()[-1]
            print("expected", amount, "exit", run.returncode, result)
            assert run.returncode == code
            assert (
                "Unexpected transaction amount" if code else "OK: transaction 37"
            ) in result
