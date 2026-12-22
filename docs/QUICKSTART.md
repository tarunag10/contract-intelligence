# Quick start

This walkthrough uses synthetic data only.

1. Check the package and registries:

   ```sh
   python -m contract_intelligence.cli validate
   python -m contract_intelligence.cli workflow --list
   ```

2. Frame the matter. Copy the intake template in `templates/` and record the reviewer, jurisdiction, governing law, parties, execution status, document versions and the actual question. Mark missing material as outstanding.

3. Review a matter request:

   ```sh
   python -m contract_intelligence.cli workflow review
   python -m contract_intelligence.cli review examples/worked-example/matter-request.json
   ```

4. Run bounded checks only with explicit inputs:

   ```sh
   python -m contract_intelligence.cli deadline notice --trigger 2026-01-05 --days 5 --basis business-days --calendar examples/verified-calendar.json
   python -m contract_intelligence.cli liability-cap --contract-value 500000 --cap 100000 --claims 2 --basis aggregate
   python -m contract_intelligence.cli interest --principal 10000 --rate 8 --from 2026-01-01 --to 2026-04-01 --basis simple --day-count actual-365
   ```

   These commands are arithmetic illustrations. They do not decide legal effect, enforceability or authority.

5. Compare two supplied versions:

   ```sh
   python -m contract_intelligence.cli compare-documents examples/worked-example/clause-v1.txt examples/worked-example/clause-v2.txt
   ```

6. Run the supervised agent team only through a trusted runner. See `knowledge/agents/PROTOCOL.md`. The output is a draft for solicitor review or a blocked/provisional result. It is never approval to act.

7. Work through the complete fictional walkthrough in [WORKED_EXAMPLE.md](WORKED_EXAMPLE.md).
