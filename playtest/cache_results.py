"""Record what the real checker says about each problem's untouched starter and its model answer.

    python playtest/cache_results.py <out folder> [pricing|claims|reinsurance|capital ...]

The output holds solution numbers: keep it in a scratch folder, never in the repository.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import play  # noqa: E402

out = Path(sys.argv[1])
for key in sys.argv[2:] or [r["key"] for r in play.ROTATIONS]:
    rot = play.rotation(key)
    for p in play.load_game(rot)["problems"]:
        for kind in ("starter", "solution"):
            res = play.run_checks(rot, p, solution=kind == "solution")
            (out / f"{key}_{p['id']}_{kind}.json").write_text(json.dumps(res), encoding="utf-8")
        print(key, p["id"], "ok", flush=True)
