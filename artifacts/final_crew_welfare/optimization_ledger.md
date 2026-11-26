# Optimization decisions

## Candidate 1

**Rolled back**. Development passes changed from 5 to 1.
Diagnosis: prompt defect. Target development IDs: [1, 3, 4, 9, 12, 14, 15, 16, 17, 18, 19]. Regressions: [0, 6, 7, 20].

Changed field: `system_prompt`.

Before: Ensure the information provided to North Sound crew and shore staff is clear, professional, and relevant to welfare eligibility, leave, travel, and reimbursement.

After: Ensure the information provided to North Sound crew and shore staff is clear, professional, and relevant to welfare eligibility, leave, travel, and reimbursement. Validate the requested fields and units before returning an answer.

