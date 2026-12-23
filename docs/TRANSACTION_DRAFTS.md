# Corporate, financing and joint venture drafts

These are five original short-form exercises. They are separate from the services templates. Use synthetic local inputs. A successful result is a working draft for review. It establishes no legal authority, execution readiness or enforceability.

In the full Python workspace choose **Transaction drafts**. Pick an instrument and fictional or empty terms, choose a party, then set the negotiating options. Retention reveals two additional fields in the share purchase exercise. Select **Run check**. Save clean wording and review notes separately before changing screens. **Compare with reported execution** carries only the proposed wording, its hash and identifying fields to [execution intake](EXECUTION_INTAKE.md). Supply the actual comparison evidence separately.

## Rehearsal

In a private directory, request a catalogue, inspect its fictional examples and render the share purchase sample.

~~~sh
printf '%s\n' '{"action":"catalogue"}' > transaction-catalogue.json
contract-intel transaction transaction-catalogue.json
printf '%s\n' '{"action":"example"}' > transaction-example.json
contract-intel transaction transaction-example.json > share-purchase.json
contract-intel transaction share-purchase.json
~~~

Each catalogue item contains a complete example request. Supply action draft, form_id, role, answers and variants. Every field without a condition is required. The examples never fill missing answers. Dates use YYYY-MM-DD and money uses whole GBP. Actor names must be distinct. The party role changes negotiation advice only. The two explicit variant elections control operative text.

| ID and perspectives | Elections | Key checks |
|---|---|---|
| COR-01 buyer / seller | cash or retention, title cap at price or general limit | Evidence of consent, delivery against payment, exposure and title |
| COR-03 majority / minority | borrowing consent and participation in a sale or first offer | Majority 51–99%, voting rights, constitution, deadlock |
| FIN-01 lender / borrower | free or consent-based prepayment, acceleration by notice or automatically after cure | Single draw, simple interest in basis points, actual days over 365 |
| FIN-06 creditor / guarantor | evidence of default or enforcement, discharge or expiry mechanism | Named debtor and facility, demand deadline and aggregate limit |
| JVT-02 partner_a / partner_b | approval of overruns and creator or joint ownership | Budget, net receipts allocation, contribution duties and exit |

For the sample share purchase, change payment to retention and add retained of 45000 and release_date of 2028-01-10 to answers. The GBP 300,000 total becomes GBP 255,000 at completion and GBP 45,000 retained. A retention equal to the price or release on or before completion blocks rendering. Remove both conditional fields when switching back to cash.

Review the numbered clauses and the exact UTF-8 SHA-256 of the rendered text separately from the negotiating positions, alternatives and escalation conditions. A blocked response omits operative content. The human reviewer must settle ancillary documentation, disclosures, security, tax, approvals, local legal requirements and signing arrangements. Nothing is signed or dispatched.
