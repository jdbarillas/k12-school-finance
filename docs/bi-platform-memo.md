# BI platform memo (draft)

Date: December 24, 2026. For: a small K-12 finance analytics team that already uses dbt Core and Snowflake.

## Recommendation

**Pilot Hex for two weeks, with Power BI as the fallback.** Of the four tools compared, Hex is the only one where
we found a documented way to import metric definitions from a dbt Core project without a paid dbt plan. That keeps one
definition of figures such as per-pupil spending. No tool was tried for this memo, so the pilot has to prove it.

**Choose Power BI instead if** many people need their own row-level access, or the organization already pays for
Power BI licenses.

## Comparison

Costs assume 3 report authors and 25 viewers, at US list prices.

| | Hex | Power BI | Tableau Cloud | Looker |
|---|---|---|---|---|
| **License per year** | $2,700 (Team: 3 authors x $75 a month), if viewers are free | $4,704 (Pro: 28 people x $14 a month) | $7,200 (Standard: 3 x $75 + 25 x $15 a month) | By quote |
| **Using our dbt metrics** | Imports them from dbt Core's manifest file [1] | Connector in preview; needs a paid dbt plan [2] | Connector available; needs a paid dbt plan [3] | None found in Google's docs. Rewrite them in LookML |
| **Extra dbt cost per year** | None | $3,600 (Starter: 3 x $100 a month) [4] | $3,600 | None, but a second set of definitions |
| **Row-level access** | Through each person's Snowflake login; Enterprise plan, by quote [5] | Built in, for people with the Viewer role [6] | Central policies need Enterprise: $14,640 a year instead of $7,200 [7] | Built in, through access filters [8] |
| **Version control** | Metrics stay in our Git repository [1] | Project files are text, made to work with Git [9] | Not researched | Built in: each project is a Git repository [10] |

## Why not the others

- **Power BI** is inexpensive and has strong access controls. But using our metrics means a preview connector
  plus a paid dbt plan, or rewriting every metric and keeping two versions in step.
- **Tableau** works with dbt's metrics too, at a higher total cost for this team.
- **Looker** has strong governance, but its strength is its own modeling language. The team already does that
  job in dbt.

## What the pilot must show

1. All eight metrics import, including per-pupil growth, which compares two years. Hex skips some metric types, and its
   import needs extra settings in the dbt files.
2. Results match `mf query` for every state and year.
3. Viewers are free on the Team plan. Hex's own pages are not consistent on this.
4. A finance user who does not write SQL can answer three typical questions alone.

If 1 or 2 fails, choose Power BI.

## Limits of this memo

- Prices were read on December 24, 2026. The Power BI page was opened directly. The Tableau, Hex and dbt prices
  came from search results for the vendors' own pages. Confirm all of them, and ask about education discounts.
- It leaves out Snowflake usage, training and setup time.

## Sources

Prices: [Hex](https://hex.tech/pricing/),
[Power BI](https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing),
[Tableau Cloud](https://www.tableau.com/pricing/cloud), [Looker](https://cloud.google.com/looker/pricing).

1. [Hex: syncing from dbt MetricFlow](https://learn.hex.tech/docs/connect-to-data/semantic-models/semantic-model-sync/dbt-metricflow)
2. [dbt: Power BI connector](https://docs.getdbt.com/docs/platform-integrations/semantic-layer/power-bi)
3. [dbt: Tableau connector](https://docs.getdbt.com/docs/platform-integrations/semantic-layer/tableau)
4. [dbt pricing](https://www.getdbt.com/pricing) and [Semantic Layer plans](https://docs.getdbt.com/docs/use-dbt-semantic-layer/sl-faqs)
5. [Hex: OAuth data connections](https://learn.hex.tech/docs/connect-to-data/data-connections/oauth-data-connections)
6. [Microsoft: row-level security](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security)
7. [Tableau: Data Management license](https://help.tableau.com/current/online/en-us/dm_license.htm). Enterprise is 3 x $115 + 25 x $35 a month
8. [Looker: access control](https://docs.cloud.google.com/looker/docs/access-control-and-permission-management)
9. [Microsoft: Power BI projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview)
10. [Looker: LookML concepts](https://docs.cloud.google.com/looker/docs/lookml-terms-and-concepts)
