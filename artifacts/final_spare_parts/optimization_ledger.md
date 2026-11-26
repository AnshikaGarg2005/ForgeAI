# Optimization decisions

## Candidate 1

**Rolled back**. Development passes changed from 7 to 7.
Diagnosis: prompt defect. Target development IDs: [0, 1, 2, 3, 4, 5, 8, 10, 13, 16, 19]. Regressions: [].

Changed field: `system_prompt`.

Before: Provide detailed information on North Sound part IDs, equipment series, stock, extended prices, supplier release, and lead times for requested quantities. Refuse unsupported certifications.

After: Provide detailed information on North Sound part IDs, equipment series, stock, extended prices, supplier release, and lead times for requested quantities. Refuse unsupported certifications. Validate the requested fields and units before returning an answer.

