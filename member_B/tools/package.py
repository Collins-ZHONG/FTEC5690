"""Build and verify the role-B submission package.

Two jobs:

``build``   writes ``requirements_B.txt``, ``BUILD_INFO.txt``, ``PACKAGE_README.md``
            and ``manifest.csv`` (SHA-256 per file), then zips everything under a
            single top-level folder.

``verify``  extracts the zip into a temporary directory, re-runs the whole pipeline
            there with the same interpreter, and compares the SHA-256 of every
            regenerated result table against the manifest. This is the check the
            project plan asks for ("check that the data, the code and the report in
            the ZIP are reproducible"): a manifest alone only proves files were not
            corrupted, not that the code regenerates them.

The manifest deliberately excludes itself (a file cannot contain its own hash) and
``BUILD_INFO.txt``; ``BUILD_INFO.txt`` records both omissions so a reviewer does not
read them as errors.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_NAME = "john_deere_2024b_role_b"
DEFAULT_ZIP = ROOT / f"{PACKAGE_NAME}.zip"

INTERPRETER = (
    r"C:\Users\wcs\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
)

INCLUDE = [
    ("member_A/data/*.csv", "input, supplied by role A"),
    ("member_B/reference/*.csv", "input, supplied by role A on 2026-11-26"),
    ("member_B/src/*.py", "code"),
    ("member_B/tools/*.py", "code"),
    ("member_B/run_all.py", "code"),
    ("member_B/README.md", "docs"),
    ("member_B/docs/*.md", "docs"),
    ("report/*.md", "report"),
    ("plans/plan_b_workplan.md", "docs, method and decision record"),
    ("plans/open_questions_b.md", "docs, role A correspondence record"),
    ("member_B/outputs/tables/*.csv", "result table"),
    ("member_B/outputs/charts/*.svg", "chart"),
]

REQUIREMENTS = f"""\
# Role B runtime requirements.
#
# The sandbox has no network, so these are the versions actually present in the
# bundled interpreter; nothing else is needed and nothing can be installed.
# Interpreter: {INTERPRETER}
#   (Python 3.12.14; "python" is not on PATH in this environment)

numpy==2.3.5
pandas==3.0.1

# Standard library only (no pins needed): argparse, csv, dataclasses, datetime,
# hashlib, math, pathlib, re, xml.etree, zlib.
#
# Deliberately NOT used, and confirmed absent:
#   matplotlib  charts are hand-written SVG; see member_B/src/charts.py
#   scipy       one bisection for the yield solve; see pool_model.solve_pool_yield
#   pypdf       prospectus text is recovered with re + zlib; see tools/pdf_text.py
#   pytest      gates are assert-style rows written to Validation_B.csv
"""

PACKAGE_README = f"""\
# {PACKAGE_NAME}

角色 B 的交付包：John Deere Owner Trust 2024-B 汇总池现金流瀑布与压力测试。

## 先看什么

1. `report/john_deere_2024b_report.md` —— 报告 §4–§8（§1–§3 由角色 A 负责，未包含）。
2. `member_B/outputs/tables/` —— 结果表；`Validation_B.csv` 是 761 条门槛明细。
3. `member_B/outputs/charts/` —— 7 张 SVG 图。
4. `manifest.csv` —— 每个文件的 SHA-256（不含自身与本文件）。

## 怎么复现

```bash
python member_B/run_all.py --stage all
```

需要 `numpy` 与 `pandas`（版本见 `requirements_B.txt`）；其余全部为标准库。
环境无网络，`matplotlib` / `scipy` / `pypdf` 均不可用且未使用。

运行结束应打印 `RESULT: all gates passed` 并以 0 退出；任一门槛失败则以非零退出。

## 目录

```
{PACKAGE_NAME}/
├─ report/                报告正文
├─ member_B/
│  ├─ run_all.py          一条命令编排全部阶段与门槛
│  ├─ src/                模块：清洗 / 池模型 / 瀑布 / 指标 / 情景 / 图 / 校验 / 监测
│  ├─ tools/              pdf_text.py（离线提取招股书）、package.py（打包与验证）
│  ├─ reference/          角色 A 于 2026-11-26 提供的 5 个合同附件
│  ├─ docs/assumptions.md 参数登记表（每个数字的来源与敏感性）
│  ├─ outputs/tables/     结果表
│  └─ outputs/charts/     SVG 图
├─ member_A/data/         角色 A 的输入表（只读，未修改）
├─ plans/                 方法论与决策记录、与角色 A 的答复往来记录
├─ manifest.csv           文件级 SHA-256
├─ BUILD_INFO.txt         构建时间、解释器与依赖版本、门槛汇总
└─ requirements_B.txt     运行时依赖
```

## 边界声明

- 本项目是**汇总池模型**，不使用也不声称使用贷款级数据（SEC 该发行人无 ABS-EE）。
- 已验证的恒等式见 `member_B/outputs/tables/Validation_B.csv`；现金与池余额**不可逐月闭合**，
  模型只保证结构恒等式，详见报告 §4.4。
- 报告 §5.2 说明了 Base 损失率常数的适用窗口与漂移监测结果。
"""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect() -> list[tuple[Path, str]]:
    seen: dict[Path, str] = {}
    for pattern, role in INCLUDE:
        for path in sorted(ROOT.glob(pattern)):
            if path.is_file() and "__pycache__" not in path.parts:
                seen.setdefault(path, role)
    return sorted(seen.items(), key=lambda item: item[0].as_posix())


def write_manifest(files: list[tuple[Path, str]]) -> Path:
    import csv

    path = ROOT / "manifest.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["path", "role", "bytes", "sha256"])
        for file, role in files:
            writer.writerow([file.relative_to(ROOT).as_posix(), role, file.stat().st_size, _sha256(file)])
    return path


def _gate_lines() -> list[str]:
    """Gate summary quoted into BUILD_INFO; a note if the pipeline has not run."""
    path = ROOT / "member_B" / "outputs" / "tables" / "gate_summary.csv"
    if not path.exists():
        return ["gate summary not found; run the pipeline first"]
    import csv

    lines = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            lines.append(
                f"{row['gate']}: {row['pass']} pass, {row['fail']} fail, {row['missing']} missing"
            )
    return lines


def write_build_info() -> Path:
    import numpy
    import pandas

    path = ROOT / "BUILD_INFO.txt"
    lines = [
        "John Deere Owner Trust 2024-B - role B package",
        f"built at             : {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "data freeze          : 2026-11-25 (29 payment months, 2024-07 .. 2026-11)",
        f"interpreter          : {sys.version.split()[0]} at {sys.executable}",
        f"numpy / pandas       : {numpy.__version__} / {pandas.__version__}",
        "",
        "rebuild one command  : python member_B/run_all.py --stage all",
        "gates (expect all ok):",
        *[f"  {line}" for line in _gate_lines()],
        "",
        "manifest.csv hashes every packaged file except manifest.csv itself and this",
        "file. A file cannot contain its own SHA-256, and these gate lines are quoted",
        "from the run that produced the manifest, so both are excluded by design.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def build(zip_path: Path = DEFAULT_ZIP) -> Path:
    requirements = ROOT / "requirements_B.txt"
    requirements.write_text(REQUIREMENTS, encoding="utf-8")
    info = write_build_info()
    readme = ROOT / "PACKAGE_README.md"
    readme.write_text(PACKAGE_README, encoding="utf-8")

    files = collect()
    for extra in (requirements, info, readme):
        if extra not in [f for f, _ in files]:
            files.append((extra, "build"))
    files.sort(key=lambda item: item[0].as_posix())
    manifest = write_manifest(files)

    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file, _ in files:
            archive.write(file, f"{PACKAGE_NAME}/{file.relative_to(ROOT).as_posix()}")
        archive.write(manifest, f"{PACKAGE_NAME}/manifest.csv")

    total = len(files) + 1
    print(f"[package] {total} files -> {zip_path.name} ({zip_path.stat().st_size / 1e6:.2f} MB)")
    by_role: dict[str, int] = {}
    for _, role in files:
        by_role[role] = by_role.get(role, 0) + 1
    for role, count in sorted(by_role.items()):
        print(f"[package]   {count:3d}  {role}")
    return zip_path


def verify(zip_path: Path = DEFAULT_ZIP) -> int:
    """Extract, re-run, and compare every regenerated result against the manifest."""
    import csv

    if not zip_path.exists():
        raise SystemExit(f"missing archive: {zip_path}")
    # Extract inside the workspace, not the OS temp directory: under the file
    # sandbox, creating directories under %TEMP% is denied (WinError 5), while the
    # session workspace is writable. The folder is removed in the finally block.
    workdir = ROOT / ".package_verify"
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    try:
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(workdir)
        root = workdir / PACKAGE_NAME
        result = subprocess.run(
            [sys.executable, str(root / "member_B" / "run_all.py"), "--stage", "all"],
            cwd=root, capture_output=True, text=True,
        )
        print(f"[verify] pipeline exit code {result.returncode}")
        if result.returncode != 0:
            failures.append(f"pipeline exited {result.returncode}")
            print(result.stdout[-2000:])
            print(result.stderr[-2000:])
        elif "RESULT: all gates passed" not in result.stdout:
            failures.append("pipeline did not report 'all gates passed'")

        recorded: dict[str, str] = {}
        with (root / "manifest.csv").open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                recorded[row["path"]] = row["sha256"]

        checked = 0
        for relative, expected in sorted(recorded.items()):
            if not relative.startswith("member_B/outputs/"):
                continue
            path = root / relative
            if not path.exists():
                failures.append(f"missing after re-run: {relative}")
                continue
            checked += 1
            if _sha256(path) != expected:
                failures.append(f"differs after re-run: {relative}")
        print(f"[verify] compared {checked} regenerated output files against the manifest")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    if failures:
        print(f"[verify] FAILED ({len(failures)} issue(s)):")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("[verify] OK: the archive rebuilds every result table byte-for-byte")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "verify", "both"])
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    args = parser.parse_args(argv)
    if args.action in ("build", "both"):
        build(args.zip)
    if args.action in ("verify", "both"):
        return verify(args.zip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
