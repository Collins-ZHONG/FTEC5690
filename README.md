# FTEC5690 | John Deere Owner Trust 2024-B

This project reconstructs the cash-flow waterfall for an equipment-loan securitisation, replays 29 disclosed payment months, and models net-loss, prepayment and clean-up-call scenarios.

## Reproduce the model

Use Python 3.12. From the repository root, install the pinned dependencies and run:

```bash
python -m pip install -r requirements_B.txt
python member_B/run_all.py --stage all
```

The run should end with `RESULT: all gates passed`. The current release passes 761 checks across G1–G7.

- [Results and validation tables](member_B/outputs/tables/), including the waterfall, scenario results and assumption-drift monitor.
- [Seven charts](member_B/outputs/charts/) and [model assumptions](member_B/docs/assumptions.md).
- [Source data and extraction instructions](member_A/README.md), including original exhibits, prepared inputs and reconciliation.
- [Model documentation](member_B/README.md) and [analysis notes](report/john_deere_2024b_report.md).
- [English report source](https://github.com/kevincai14/FTEC5690-Project-Final-Report), maintained in the separate LaTeX repository.

The [role-B reproducibility bundle](PACKAGE_README.md) contains the prepared inputs, model and outputs. The course submission also requires the final report PDF, original source data and the signed contribution statement.

Data freeze: 25 November 2026. The analysis uses aggregate collateral and note-class data.
