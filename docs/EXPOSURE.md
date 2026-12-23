# Shared liability pool and fee window

Use the offline `exposure` command with a JSON request or import the function. This exercise assumes one currency, one aggregate and one nested sublimit. Verify the contractual fee definition, period, classification, claim order and exclusions with the reviewer before using any result. The calculation does not decide those inputs.

```python
from contract_intelligence.exposure import calculate

request = calculate({"action": "example"})
report = calculate(request)
assert report["fee_total"] == 10000
assert report["aggregate"] == 60000
assert [r["applied"] for r in report["allocations"]] == [30000, None, 30000]
assert report["notice_cutoff"] == 335
```

The example uses GBP **minor units**. A 10,000-unit payment is £100.00. The user supplies the currency scale and a common day zero for every date. No conversion, foreign exchange or rounding occurs.

| Input | Interpretation |
|---|---|
| currency | Three uppercase ASCII letters, label only. No exchange rates or currency registry. |
| window_start, window_end | Nonempty half-open interval. Count payments on the start day and exclude those on the end day. |
| fees | Up to 100 paid-fee records with day and amount. Supply each eligible payment once. Duplicate rows count twice. Do not silently include invoices or negative credits. |
| floor | The aggregate is the greater of this amount and the included fee total. No percentage, reset or per-claim multiplier. |
| subcap | A single nested pool consuming capacity inside the aggregate. A remaining nested balance is unusable once the aggregate is exhausted. |
| claims | Up to 100 records with kind and amount, processed exactly in list order. Do not supply one event twice. |
| renewal_day, notice_days | Abstract calendar-day indices and subtraction only. A negative result gives a null cutoff and a blocker. No civil date conversion or service rules. |

Amounts are integers from zero through 10¹² per input. Days are integers from zero through 10⁷. Booleans, fractions, unknown classifications and additional keys are invalid. An ordinary claim consumes only the aggregate. A nested claim consumes both balances once and is limited by both. An excluded amount consumes neither balance. Its applied value is null and its face value is included in excluded_total. No recovery is predicted.

## Counterexamples and boundaries

- With aggregate 100, nested limit 30 and a nested claim of 50 followed by an ordinary claim of 80, the model allocates 30 and 70. Independent limits could produce 30 and 80. This tool does not compute independent limits.
- Two ordinary claims of 80 under one pool of 100 receive 80 and 20. A separate per-claim model could allocate 160.
- A fee at day 365 belongs to [365, 730), not [0, 365). Using both endpoints inclusively would double count it.
- A renewal on day 30 with 30 days' notice gives day zero. Day 29 with that notice period falls before the represented history. Supply earlier history before relying on a deadline.

## Technical checks

The pinned Lean 4.19.0 library in [Exposure.lean](../formal/ContractReview/Exposure.lean) proves payment bounds, excluded-claim treatment, preservation of the nested pool for ordinary claims, conservation and cumulative bounds over arbitrary finite claim sequences, adjacent fee-window additivity and the notice subtraction boundary. All amounts are natural numbers in the model. The theorems do not prove that any contract adopts these assumptions, that source facts are true, or that the Python implementation is correct for all inputs.

Run from the repository root after installing the project test dependencies and pinned toolchain:

```sh
python -m unittest discover -s tests -p test_exposure.py -v
(cd formal && lake build)
(cd formal && lake env lean Audit.lean) > /tmp/contract-axioms.txt
python formal-bridge/check_axioms.py /tmp/contract-axioms.txt --formal-dir formal
CONTRACTREVIEW_REQUIRE_REAL_BINARY=1 python -m unittest discover -s formal-bridge/tests -v
```

The Python test uses independent token consumption for 144 small pool combinations. The bridge test generates 39 deterministic requests and compiles closed Lean equalities over the resulting fees, limits, intermediate balances, final state and notice cutoffs. Only internal fixtures generate Lean syntax. No user document is executed, and the ordinary Python command does not invoke Lean. The existing formal workflow discovers the bridge test automatically. The required-binary job fails if the compiler or built module is absent. A skipped parity test is not a pass.
