# 对 A 版报告（main.tex）的核对结果与补丁

> 历史审阅记录（2026-11-30）。下方补丁描述的是当时稿件，现行报告见独立 LaTeX 仓库。

核对基准：冻结于 2026-11-25 的 29 期数据、`member_B/outputs/tables/` 的 23 张结果表、
`Validation_B.csv`（761 项）。**只列重大问题，不考虑措辞。**

---

## 一、结论：没有重大事实错误

我把报告里的数字逐项对回结果表，**没有发现错误陈述**。抽样核对（全部命中）：

| 报告位置 | 报告数值 | 结果表来源 | 一致 |
|---|---|---|---|
| Exec / §6.1 | 清仓 2028-02；A-4 WAL 4.177 → 3.663；IRR 差 0.24bp | `scenario_results.csv` | ✅ |
| Exec / §6.3 | 42 格、A-4 唯一缺口 \$1,513,336（1.65%）、A-3 2028-06 清偿 | `grid_surface.csv` | ✅ |
| Exec / §6.5 | 24× 时证书 0、储备动用 \$11.96m、A-4 全额 | `loss_absorption.csv` | ✅ |
| §4.1 表 | 季节 5.7541/0.246/0.659/+0.004；平滑 5.5238/0.574/0.884/−0.482 | `feedback_split_comparison.csv` | ✅ |
| §5 表 | G1 117 / G2 5 / G3 32 / G4 551 / G5 15 / G6 34 | `gate_summary.csv` | ✅（缺 G7，见下） |
| §5 表 | A-1 0.343/5.732、A-2A 1.185/5.548、A-2B 1.185/5.271 | `returns_historical_issue.csv` | ✅ |
| §6.4 | 发行人 10% CPR 下 2.83/3.74；模型 2.65/3.66；43rd = 2028-01，模型晚一期 | `reference/issuer_wal.csv` | ✅ |
| §3.1 | 1,109 项 + 216 项工作簿对照 | `member_A/data/*` | ✅（216 实测核对通过） |
| §2 表 | 19,156 笔、\$1,694.00m / \$1,670.00m、APR 4.745%、45.42 月、62.39%/31.91% | `InitialPool.csv`、`PoolComposition.csv` | ✅ |

特别值得肯定：§6.3 把"24× + CPR 0 才有 A-4 缺口"和"24× + CPR 10% 只有证书归零"**分成两句写清了**，
§1 也说 "These are distinct scenarios"——这是最容易写错的地方，A 处理对了。

**A 还抓到了我输出里的两个真 bug**（§7 末段），已确认并修复：

| A 的描述 | 实情 | 处理 |
|---|---|---|
| "The underlying CSV also repeats the tranche name in the legal-date column." | `scenario_results.csv` 的 `legal_final` 列写成了档位名（`A-3`/`A-4`） | 已改为 `2029-03-15` / `2031-05-15` |
| "Its reporting field for outstanding at maturity uses the end of the simulated series." | `outstanding_at_final` 取的是序列末值，不是法定到期月 | 已拆为 `outstanding_at_legal_final` 与 `outstanding_end_of_series` 两个字段 |

这两处修复后**所有数字不变**，761 项门槛仍全绿。

---

## 二、必改：三处校验计数已过时（754 → 761，六组 → 七组）

这是唯一的硬错误——报告描述的是我上一版交付物。

| 位置 | 现状 | 应改为 |
|---|---|---|
| L251 | "produced **754** passing checks"、"the model's **six** validation groups" | 761、seven |
| L258–267 表 | 只到 G6，Total **754** | 加 G7 行，Total **761** |
| L451（附录） | "**754** validation checks across **six** groups" | 761、seven |

### 补丁 1：L251 两句

```latex
The model checks contract and dataset identities, calibration, historical Note Value, class waterfall output, investor measures, scenario properties and assumption-drift consistency. A full execution produced 761 passing checks.
```

### 补丁 2：§5 表格（在 G6 行之后、`\midrule` 之前插入一行）

```latex
G7 & Assumption-drift monitor and verdict bands & 7 \\
```
并把该表的 `Total & & 754` 改为 `Total & & 761`。

### 补丁 3：附录 L451

```latex
\texttt{gate\_summary.csv} & 761 validation checks across seven groups. \\
```

---

## 三、必加：Base 损失率的适用窗口（这是唯一缺失的实质内容）

报告的 §6.1 只说 0.663% 是历史均值、"differs from the cumulative loss observed since issuance"，
但**没有说这个常数在窗口内是否稳定**。我新增的漂移监测（G7）给出的答案是：
它只在 2025-03 至 2026-05 的 14 期里吻合，两端都偏离。

不写这一段的后果：读者会以为 0.663% 是一个随时可用的常数；一旦有人用近 6 个月的实绩去质疑，
报告没有预备答案。而把窗口说清之后，结论反而更强——**近 6 个月的水平仍落在网格 1×–2× 之间，
所以情景范围不需要动**。

### 补丁 4：在 §6.1 第 295 行那段之后插入

```latex
\textbf{Loss-rate applicability.} The 0.663\% Base rate is a sample average and its fit is not uniform across the window. Comparing a trailing six-month mean with that rate, the constant lies within a $\pm 25\%$ band only from March 2025 to May 2026, fourteen of the twenty-nine periods. It is below the band in late 2024 while losses were still seasoning, and above it from June 2026 because the remaining balance has fallen by 74\% since issuance, so the same dollar loss is divided by a smaller base. Under the current-balance convention the trailing rate is 1.216\% per year, 83\% above the assumption. On the initial-balance convention used by the issuer it is 0.392\%, 41\% below. The divergence is therefore driven mainly by the denominator; dollars of loss have risen by about one fifth. This is a limitation of a constant-rate form rather than an error in the level, and it does not disturb the scenario results: 1.216\% per year falls between the first and second loss rungs of the grid, 0.663\% and 1.327\%. Monitoring detail is in \texttt{drift\_status.csv} and \texttt{assumption\_drift.csv}.
```

### 补丁 5：同处插入图 07

```latex
\chart{07_assumption_drift}{Realised net-loss rate as a trailing six-month mean under two denominators, against the constant Base assumption. The current-balance convention rises as the pool seasons; the initial-balance convention stays flat.}{0.88}
```

> 图文件：`member_B/outputs/charts/07_assumption_drift.svg`。
> 本机没有任何 SVG→PNG 转换器（LibreOffice / Inkscape / ImageMagick 均未安装），
> 请用你们生成另外 6 张 PNG 的同一流程转换后放入 `figures/07_assumption_drift.png`。

### 补丁 6：Exec Summary 补一句（可选，但建议）

在 "Credit risk." 段末尾追加：

```latex
 The Base loss rate is a sample average whose fit varies across the window; recent six-month net losses annualise about 1.8 times higher on the current-balance basis, a level that still lies inside the tested loss range.
```

---

## 四、应删：§7 L380 的两句已过时

修复后这两句不再成立：

```latex
Its reporting field for outstanding at maturity uses the end of the simulated series. The underlying CSV also repeats the tranche name in the legal-date column.
```

建议替换为一句描述字段语义：

```latex
Outstanding at maturity is measured as of the legal-final month, and the end-of-series balance is reported as a separate field.
```

---

## 五、附录输出表补两行（可选）

```latex
\texttt{drift\_status.csv} and \texttt{assumption\_drift.csv} & Loss-rate and prepayment drift against the assumptions in force. \\
\texttt{manifest.csv} and \texttt{BUILD\_INFO.txt} & Per-file SHA-256, build metadata and the gate summary. \\
```

---

## 六、一处可选的一致性改进（不是错误）

§7 已如实说明："The model uses closing Note Value to test eligibility and opening Note Value as the buyout proxy."
这确实是我代码里的**一期错位**：触发用期末 Note Value，买回价用期初 Note Value。
方向偏保守（买回价略高于触发时的 Note Value），A 已把它写成限制。

如果要消除，需要把买回价改为与触发同一时点，**会改变赎回月份与后续全部 WAL/IRR 数字**。
**建议不改**——理由与"不把网格推到 40× "相同：改动成本高于收益，且现有表述已经诚实。

---

## 七、一条流程提醒

附录写"The companion analysis repository uses commit 8b62479"。如果最终提交的是 ZIP，
这个 commit 应当对应**打包时的工作树状态**；否则评阅者无法用 commit 复核 ZIP 内容。
建议在 `BUILD_INFO.txt` 里补一行 commit，或把该句改为指向 `manifest.csv` 的 SHA-256。
