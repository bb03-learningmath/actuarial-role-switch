# Problem 4: hints

## Hint 1: the shape of a burning cost
Burning cost asks: "if the 2026 layer had sat over each past year, what would it have paid, relative to the premium
base?" Put the losses and the premium base in the **same 2026 terms**:
- losses: as-if to 2026Q3 cost levels, net of QS, through the layer, then developed to ultimate (recent years are
  immature), then capped at the AAL
- premium base: GNPI, on-levelled to 2026 **rate** levels (a 2019 pound of premium would be worth more at 2026 rates)

Then **rate = Σ losses / Σ on-levelled GNPI** over the years you include, and the expected 2026 loss is rate × 2026 GNPI.

The 2020 question: what drives *large bodily-injury* losses? Did lockdown reduce them as much as it reduced
fender-benders? With only a handful of layer losses in seven years, what does dropping a year do to credibility?
Check what 2020 actually contributes before you decide.

## Hint 2: method
1. **Scenario sheet**: `Infl_Rate` = INDEX(rates, MATCH(InflScenario, names, 0)).
2. **Index sheet**: 2026Qq = index(2025Q4) × (1 + Infl_Rate)^(q/4). Use formulas, never typed numbers.
3. **Listing**: quarter key → index at loss → as-if to 2026Q3 → × (1 - QS) → MIN/MAX layer.
4. **Years**: on-level factor = RL_2026 / rate level of the year. Layer loss = SUMIFS by accident year.
   developed = layer × LDF; capped = MIN(AAL, developed); included = 0 for 2020 if you exclude it.
5. **Pricing**: BC rate = SUMPRODUCT(capped, included) / SUMPRODUCT(OL GNPI, included). Don't average the yearly
   rates: that gives 2019 (half a year of premium) the same weight as 2025.
   Technical premium = E × (1 + Risk_Load) / (1 - Brokerage - RI_Expenses). Brokerage is a % of the premium
   charged, hence the division.
6. Flip the switch Low → Base → High and Paste Special > Values each technical premium into `P4_TP_*`. Save
   with the switch on Base.

**Scenario-switch primer.** Data > Data Validation > List with source `Low,Base,High` gives a dropdown. Everything
downstream reads one cell (`Infl_Rate`), so the whole model re-prices when the dropdown changes. Name the switch cell,
keep it on one sheet, and colour it so nobody misses it.

**Optional: What-If Data Table** (Data > What-If Analysis > Data Table). Put Low/Base/High down a column, put
`=P4_TechPremium` one row above and one column to the right of the first value, select the block, and choose
Data Table with *column input cell* = the InflScenario cell. Excel re-runs the model for each value. Still paste the
three results as values into `P4_TP_*`: the checker wants plain numbers. Large Data Tables slow workbooks down,
which is why many firms set calculation to "Automatic except data tables".

## Hint 3: nearly the formulas
```
Index!B46   =$B$45*(1+Infl_Rate)^(C46/4)
Listing!G2  =D2*INDEX(Idx_Value,MATCH("2026Q3",Idx_Quarter,0))/F2
Years!D2    =RL_2026/C2          Years!I2 =MIN(AAL,F2*G2)       Years!J2 =IF(AND(Exclude2020="YES",A2=2020),0,1)
P4_BC_Rate  =SUMPRODUCT(Years!I2:I8,Years!J2:J8)/SUMPRODUCT(Years!E2:E8,Years!J2:J8)
```
