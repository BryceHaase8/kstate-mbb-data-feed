# Website implementation • Retention Strategy V1.7
Use this package and START-HERE.md with the verified Offer Comparison V1.6 parent.
## 1. Retention Board
Redesign the existing retention input table.
Include a compact financial summary showing:
- Total roster budget.
- Eligible returners.
- Mandatory retention commitments.
- Outside-rotation commitments.
- Available acquisition budget.
The player table should include:
- Headshot and clickable player name.
- Position.
- Eligibility.
- Projected Impact.
- System Fit.
- Projected Market Value.
- K-State Value.
- Editable planned retention salary.
- K-State Value minus planned salary.
- Must Keep / Open / Let Walk classification.
Use meaningful conditional formatting and consistent two-decimal Impact/WAB presentation where applicable.
Allow sorting, searching and importing retention assumptions from the current roster.
Make departure obligations editable but collapse unnecessary advanced controls and diagnostics.
Clearly identify missing model information without hiding eligible returners.
Default to the active roster's rotation size where appropriate.
## 2. Retention Landscape
Replace the existing three-plan-only presentation with a retention-count analysis.
Show an interactive chart representing the strongest evaluated roster at each feasible number of retained rotation players.
Support switching among:
- WAB.
- NCAA Tournament probability.
- National rank.
- AdjEM.
- Projected wins.
- Offense.
- Defense.
- Possession Battle.
Include a 0 WAB reference line when displaying WAB.
Show retention spending and available acquisition budget in a coordinated financial visualization.
Allow clicking a retention count to filter the underlying evaluated plans.
Clearly distinguish evaluated, provisional, incomplete and infeasible results.
Never invent missing projections or interpolate through unknown combinations.
## 3. Strategy Explorer
Build a compact interactive scatterplot using the supplied retention combination results.
Default axes:
- X-axis: Retention spending.
- Y-axis: Projected WAB.
Allow changing axes to other supported financial and basketball measures.
Use color to distinguish the number of retained players.
Include:
- Interactive hover details.
- Clickable points.
- Player inclusion/exclusion filters.
- Retention count filters.
- Salary and spending filters.
- Competitive threshold filters.
- Construction requirements.
Highlight the active retention core when evaluated.
Show financial-only unevaluated combinations separately where appropriate.
Display search coverage prominently but concisely.
Support progressive results, cancellation, evaluation of additional combinations and on-demand evaluation of a selected plan.
Changing display filters should not trigger unnecessary new optimization runs.
## 4. Evaluated Plan Table
Make all evaluated plans accessible through a sortable, filterable table.
Include:
- Retained player count.
- Retained player identities.
- Retention cost.
- Acquisition budget.
- Total roster spending.
- Remaining budget.
- National rank.
- WAB.
- NCAA Tournament probability.
- Evaluation status.
Use compact player headshots, names or expandable identity lists instead of long comma-separated paragraphs.
Provide shortcuts to representative plans supplied by the model:
- Highest evaluated WAB.
- Most retained players while reaching 0 WAB.
- Lowest retention spending while reaching 0 WAB.
- Strongest preferred-core plan.
- Best offense.
- Best defense.
- Best selected roster construction plan.
Do not imply that these results are global optima unless the supplied model establishes that.
## 5. Compare Plans
Reuse the visual standards and functionality established in Offer Comparison V1.6.
Allow selecting up to four evaluated retention plans for comparison.
Include the actual current roster as a reference when available.
Compare:
- Retention spending.
- Acquisition spending.
- Total roster spending.
- Budget remaining.
- Number of returners.
- National rank.
- AdjEM.
- Projected wins.
- WAB.
- NCAA Tournament probability.
- Offense and defense.
- Possession Battle.
Show meaningful differences using unrounded model values.
Use green for beneficial changes, red for detrimental changes and neutral styling for unchanged values.
Compare all nine roster construction grades and coverage measures.
Make existing team skill comparisons expandable.
Show retained, departing and incoming players using headshots, school logos and appropriate colors.
Organize complete roster comparisons by position.
Full roster details should expand at full width rather than inside individual table cells.
Allow saving verified funded plans as independent scenarios without modifying the active roster.
## 6. Player Retention Insights
Create a compact sortable player-level table using the supplied model summaries.
Include:
- Planned salary.
- Market Value.
- K-State Value.
- Competitive-plan retention frequency.
- Evaluated comparison counts.
- Best evaluated WAB with the player.
- Best evaluated WAB without the player.
- Relevant financial and roster construction differences.
Support opening the underlying with-player and without-player plans.
Clearly identify insufficient coverage.
Do not present retention frequency as a probability of returning or conditional roster comparisons as causal individual impact.
## 7. Visual standards
Make this section consistent with our improved Salary Sensitivity and Offer Comparison tabs.
Prioritize:
- Compact controls.
- Minimal unnecessary text.
- Clickable player profiles.
- Formatted currency inputs.
- Consistent two-decimal WAB.
- Interactive charts.
- Sortable tables.
- Full-width expandable details.
- Meaningful conditional formatting.
- Responsive layouts.
- Clear progress and cancellation controls.
Organize the page into five sections:
1. Retention Board.
2. Retention Landscape.
3. Strategy Explorer and evaluated plans.
4. Compare Plans.
5. Player Retention Insights.
Do not redesign the other five strategy tabs.
## 8. Validation
Use actual website projection callbacks and controlled realistic roster fixtures.
Verify:
- Retention combination counts and classification constraints.
- Accurate retention and acquisition spending.
- Search coverage and progressive result handling.
- Interactive charts and filters.
- On-demand combination evaluation.
- Preferred-core analysis.
- Player-level retention summaries.
- Multi-plan comparisons.
- Saved scenario isolation.
- Locks, eligibility and departure obligations.
- Browser responsiveness and cancellation.
- Existing Salary Sensitivity and Offer Comparison functionality.
- Existing Roster Recommendations and feed-resilience protections.
Run the inherited release checks and targeted browser regressions.
Do not claim live staff-data validation unless actually performed.
## 9. Deliverable and checkpoint
Return a complete updated Netlify-ready website ZIP.
Include an updated embedded QA report, checksum manifest and GitHub development checkpoint.
Preserve the exact latest website baseline for subsequent work.
Do not deploy or recommend uploading this individual milestone yet.
Our next development milestone is Market Scarcity, followed by Marginal Roster Value and Market Uncertainty.
We will complete first-round improvements to all six strategy tabs before making one consolidated Netlify TEST upload.
