"""Shared constants for pricing track B (builder + checker): folders and named cells."""
from __future__ import annotations

from checks import reference_pricing_B as R

FOLDERS = {
    1: "01_glm_models",
    2: "02_holdout_validation",
    3: "03_excel_rater",
    4: "04_dislocation",
    5: "05_committee_memo",
}


def tag(level: str) -> str:
    return level.replace("-", "_").replace("+", "P")


AGE_TAGS = {b: "AGE_" + tag(b) for b in R.AGE_BANDS}
TERR_TAGS = {t: "TERR_" + t for t in R.TERRS}
Q = [1, 2, 3, 4, 5]

P1_TEXT = ["Decision_AgeBands", "Decision_FreqFactors", "Decision_SevFactors", "Decision_LargeLoss", "Decision_Excluded"]
P1_NUM = ["LargeCap", "Freq_Exposure", "Freq_Claims", "Sev_OD_Claims", "OD_Share"]

P2_NUM = (["Holdout_Exposure", "Holdout_Claims", "Holdout_Loss"]
          + [f"Lift_Actual_Q{q}" for q in Q] + [f"Lift_Pred_Q{q}" for q in Q]
          + [f"DL_Actual_Q{q}" for q in Q] + [f"DL_New_Q{q}" for q in Q] + [f"DL_Cur_Q{q}" for q in Q]
          + [f"AE_{AGE_TAGS[b]}" for b in R.AGE_BANDS] + [f"AE_{TERR_TAGS[t]}" for t in R.TERRS])
P2_TEXT = ["Holdout_Scope", "Assumption_Scope", "Conclusion"]

P3_NUM = ["Target_Change", "Current_Base", "Total_Current", "Target_Premium", "New_Base", "Total_New",
          "Rebalance_Check", "Test_Current", "Test_New", "Test_Change", "Python_Test_New", "Tie_Diff"]
P3_TEXT = ["Book_Basis", "Assumption_Book"]

BUCKET_LABELS = ["below -20%", "-20% to -10%", "-10% to 0%", "0% to +10%", "+10% to +20%", "+20% to +30%", "+30% or more"]
P4_NUM = (["Disl_Median", "Disl_Pct_Over20", "Disl_Pct_Under10", "Disl_Max"]
          + [f"Bucket_{i}" for i in range(1, 8)]
          + [f"AvgChange_{AGE_TAGS[b]}" for b in R.AGE_BANDS] + [f"PctOver20_{AGE_TAGS[b]}" for b in R.AGE_BANDS]
          + ["Cap_Up", "Cap_Down", "Base_Final", "Total_Capped", "N_Capped", "Shortfall"]
          + [f"CapSens_{int(round(c * 100))}" for c in R.CAP_SENS])
P4_TEXT = ["Assumption_Funding"]
