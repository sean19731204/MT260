"""組合所有零件並輸出模型。

用法：
  python build.py              # 產生 out/wenhu.sculta、out/wenhu.glb、更新網頁模型
  python build.py --strict     # 以 Sculta 嚴格模式檢查（任何破面都算失敗）
  python build.py --only nose,front   # 只組合指定模組（加快個別調整）

需要：Python 3.9+、Node.js（npx sculta-3d）。
"""
import argparse
import base64
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from parts import nose, front, livery, chassis, interior  # noqa: E402

MODULES = {"nose": nose, "front": front, "livery": livery, "chassis": chassis, "interior": interior}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="嚴格檢查封閉實體")
    ap.add_argument("--only", default="", help="只組合指定模組，以逗號分隔")
    ap.add_argument("--no-web", action="store_true", help="不更新 web/ 的模型檔")
    args = ap.parse_args()

    names = [n.strip() for n in args.only.split(",") if n.strip()] or list(MODULES)
    lines = ['units("mm")']
    for n in names:
        part = MODULES[n].build()
        print(f"{n}: {len(part)} 行")
        lines += part

    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    script = out / "wenhu.sculta"
    glb = out / "wenhu.glb"
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")

    npx = shutil.which("npx") or "npx"
    cmd = [npx, "-y", "sculta-3d", "eval", "--scene", "--strict" if args.strict else "--no-strict",
           "--out", str(glb), str(script)]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    report = (res.stdout or "") + (res.stderr or "")
    (out / "build_report.txt").write_text(report, encoding="utf-8")
    first = report.strip().splitlines()[0] if report.strip() else "(無輸出)"
    bad = [l for l in report.splitlines() if "WT=BAD" in l or l.startswith("WARN") or l.startswith("ERR")]
    print(first)
    for l in bad:
        print("  " + l[:300])

    if not glb.exists():
        print("沒有產生 out/wenhu.glb，請看 out/build_report.txt")
        return 1
    if args.strict and res.returncode != 0:
        print("嚴格檢查未通過（詳見 out/build_report.txt）")
        return res.returncode

    if not args.no_web and not args.only:
        b64 = base64.b64encode(glb.read_bytes()).decode()
        (ROOT / "web" / "wenhu-model-base64.txt").write_text(b64, encoding="ascii")
        (ROOT / "web" / "wenhu-model-data.js").write_text(f'window.WENHU_MODEL_B64 = "{b64}";\n', encoding="ascii")
        print("已更新 web/wenhu-model-base64.txt 與 web/wenhu-model-data.js")
    print(f"完成：{glb}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
