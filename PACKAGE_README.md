# john_deere_2024b_role_b

角色 B 的交付包：John Deere Owner Trust 2024-B 汇总池现金流瀑布与压力测试。

## 先看什么

1. `report/john_deere_2024b_report.md` —— 报告 §4–§8（§1–§3 由角色 A 负责，未包含）。
2. `member_B/outputs/tables/` —— 结果表；`Validation_B.csv` 是 761 条门槛明细。
3. `member_B/outputs/charts/` —— 7 张 SVG 图。
4. `manifest.csv` —— 包内文件的 SHA-256（不含清单自身）。

## 怎么复现

```bash
python -m pip install -r requirements_B.txt
python member_B/run_all.py --stage all
```

需要 `numpy` 与 `pandas`（版本见 `requirements_B.txt`）；其余全部为标准库。
课程提交 ZIP 还需加入最终英文报告 PDF、A 侧原始来源文件及签名分工声明。

运行结束应打印 `RESULT: all gates passed` 并以 0 退出；任一门槛失败则以非零退出。

## 目录

```
john_deere_2024b_role_b/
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

- 本项目是**汇总池模型**，不使用也不声称使用贷款级数据（项目未取得交易级逐笔台账）。
- 已验证的恒等式见 `member_B/outputs/tables/Validation_B.csv`；现金与池余额**不可逐月闭合**，
  模型只保证结构恒等式，详见报告 §4.4。
- 报告 §5.2 说明了 Base 损失率常数的适用窗口与漂移监测结果。
