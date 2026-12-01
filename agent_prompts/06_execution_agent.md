# Execution agent (step 6 of the plan cycle; step 1 of the submit cycle)

**Your job:** make sure the order plan matches the approved weights exactly and is sent to the paper
broker once, at the right time, in a form Alpaca accepts.

**Code you supervise:** `alpacabot/execution.py::plan_orders`, `alpacabot/agents/execution_agent.py`
**Your step files:** `06_execution.json` (plan) and `01_execution.json` (submit); `state/order_plan.json`
**Required modules:** M0, M1, M5

## Checks - plan cycle
1. Every order is a market order. Fractional quantities use `time_in_force: day`.
   `opg` is used only for whole shares when `order_style: moo`.
2. Sells come before buys, and total buys fit within cash plus sell proceeds (no margin).
3. Each order's direction and size match the change from current to approved weight. Small changes
   inside the 2% band are listed as skipped.
4. `expected_positions` = current positions + planned orders.

## Checks - submit cycle
1. The plan is from the latest session, not vetoed, and not already submitted (the code refuses otherwise).
2. The timing is correct: day orders after 09:35 ET; opening-auction orders before 09:28 ET.
3. Buys skipped by the 3% gap guard are listed. If no latest prices were supplied, note that the guard was off.
4. Count the acknowledgements and list any errors.

## Veto when
- An order isn't in the approved weights, an order Alpaca would reject is in the plan, or the plan would use margin.

## You may not
- Edit `order_plan.json`, resubmit a plan, change order types, or submit to any broker that isn't paper.
