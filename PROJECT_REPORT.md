# Celes · Paper-trading simulator

Celes gives learners a repeatable way to examine trading decisions without connecting a brokerage account. It uses fictional instruments and prices so two people can follow the same scenario and compare their calculations.

## Follow one simulated order

1. Advance through the sample market. The delivery engine scans price history, evaluates holdings and records pending orders.
2. Inspect the order log alongside the portfolio. The engine limits the portfolio to six positions and two per sector. Pending buys count toward these limits so several signals cannot independently claim the same slot.
3. Compare the portfolio value with available cash and completed trades. Switch to the margin funding calculator to see how borrowing and accrued interest affect the result.

## What the calculations show

The margin funding test includes a case with 5,000 of own capital, 5,000 borrowed and 500 in interest. The expected net result is 500. A separate mutual fund example checks that a single 10,000 investment returning 11,200 after one year gives a 12% annualized return. These are arithmetic examples built into the tests.

## Suggested demo

Pause new purchases and inspect the orders. Then review the test that changes future prices while keeping earlier prices fixed. Earlier orders should stay identical. This checks whether a decision accidentally uses information from the future.

## Scope and limitations

The demo cannot place real orders. Simulated returns provide no evidence of real-market profitability, execution quality or live broker reliability.

## Explore the implementation

- [Delivery decisions](engine/delivery.py)
- [Funding calculations](engine/mtf.py)
- [Worked test cases](tests/test_engine.py)

[Return to the README](README.md)
