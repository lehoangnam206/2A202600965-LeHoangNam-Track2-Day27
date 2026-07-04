# Reflection (≤1 page)

**Which fault types were hardest to catch, and why?**

The hardest cases were the subtle AI-infra and lineage faults, because they sit close to the clean distribution and can look normal unless the detector combines multiple signals rather than relying on a single hard threshold.

**What would you change about your cost/coverage tradeoff, if you had another pass?**

I would keep the current one-call-per-event strategy for the main pass because it stays within budget, but I would add a small amount of selective escalation for borderline cases by re-checking only the most suspicious pillars when the first signal is near the cutoff. That would improve recall on subtle faults without blowing the budget.
