# Merchant offer decision

|Mode|Action|Block|
|---|---|---|
|existing|Evaluate the exact authorized order, validity, checkout and exclusions|Any silent change to ID, price, incentive or terms|
|optimize|Keep the authorized baseline. Test alternatives internally with separate scenario IDs|Proposed terms entering a released message|
|create|Design a baseline and variations around a real obstacle|Promotion before explicit merchant authority|

Evaluate single unit, quantity break, multipack, complementary bundle, BOGO, gift, shipping subsidy, guarantee, tier, upsell and cross-sell where relevant. Include free units in cost. For mixed SKUs use the actual total blended goods cost for one complete order and set units to one. Model actual shipping and incremental fulfillment. Price reference requires a lawful like-for-like comparison.

Run `python tools/agency.py economics examples/fold/scenario.json` or evaluate campaign scenarios with plan. Use one currency and a consistent order cohort. All amounts other than unit_cost are per order. Use null for unknowns and explicit zero for verified zero. Price is collected total after discount including shipping and taxes. Tax is remitted tax. Expected refunds exclude tax already removed. Fees, return handling, shipping and other must not overlap. Include the cost of guarantees and pick/pack.

Net revenue = price − remitted tax − expected refunds. Contribution before ads = net revenue − units × unit cost − shipping − fees − return handling − other. This gives break-even CPA when nonnegative. Break-even ROAS on net revenue = net revenue / positive pre-ad contribution. Contribution after ads subtracts CPA. Margin divides the result by positive net revenue. A negative pre-ad contribution leaves no viable acquisition budget. Separate platform gross-sales ROAS from this basis. Test higher return and fulfillment costs before recommending spend. Rounding is for display.

The arithmetic fixture gives 20 before ads, 2.15 break-even ROAS and 8 after ads. It is unrelated to any merchant price or authorization.
