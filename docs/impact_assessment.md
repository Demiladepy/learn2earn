# Impact assessment

Organiser deliverable 8. Every figure comes from [`results/metrics.json`](../results/metrics.json) unless a source is named.

## The problem in money and people

| Dimension | Size | Basis |
|---|---|---|
| Public spending on school time that produces no measured learning | **$328.1 billion a year**, 121 countries | Waste share (1 − LAYS/EYRS) × public spending on enrolled students; World Bank HCI 2020 and EdStats |
| Share of school time without learning, median country | **33.8%** | Learning-adjusted vs expected years of school |
| Children and youth out of school | **160.3 million** | Case files (UIS via Our World in Data) |
| Drop in net enrolment, primary to secondary (median) | **10.0 points** (girls), **13.3** (boys) | Case files |
| Countries below gender parity in secondary enrolment | **32** | Parity index below 0.97 |
| Countries off track for the 2030 secondary benchmark | **73 of 166** | LightGBM forecast with conformal intervals |
| Future output a year at stake from unlearned school years | **$2.7 trillion** ($3.3 trillion at the literature-average return) | HCI framework: 8% return per school year (Kraay 2018) |

## What a better allocation could buy

In 48 low and lower-middle income countries, a learning-adjusted year costs a median **$250** through today's public spending. Programmes that target teaching to a child's level or use structured lesson plans with linked materials deliver about **3 learning-adjusted years per $100**, about **$33** each (Angrist et al. 2024). That is a **7.5×** better return on the next dollar. Even at a conservative third of that benchmark ($100 per learning-adjusted year), 87.5% of these countries pay more today.

This compares a system's average cost with a programme's marginal cost: it shows where the next dollar is likely to buy more learning, not that schools could be replaced.

## Who acts on it, and how

| User | Decision LROI supports | Where in the tool |
|---|---|---|
| Ministry of finance | How much of the education budget buys learning, and what the next allocation should fund | Country profile: waste in dollars, cost per learning year |
| Ministry of education | Retention first, quality first, or both; which programmes to buy | Country type and its "Smart Buys" list |
| Development funders | Which countries to fund first, defensibly | Proven rank ranges ("Where to act first") |
| NGOs and implementers | Where reusable materials and curricula pay off (only when linked to teaching) | Evidence map, docs/evidence.md |

## SDG alignment

- **SDG 4.1** (complete primary and secondary education with relevant learning outcomes): learning gap, retention cliff, 2030 forecast.
- **SDG 4.5** (eliminate gender disparities): girls' and boys' retention gaps and parity.
- **SDG 12** (efficient use of resources): public spending that buys no learning, and the better buy.

## How we would measure success after adoption

1. Learning-adjusted years per dollar of public spending, tracked per country each HCI release.
2. Primary-to-secondary retention by sex.
3. Share of new spending going to evidence-backed "great" and "good" buys.
4. Movement of countries out of the "double gap" type.

## Risks and limits

Average vs marginal cost (stated above); data years differ (learning 2020, spending up to 2018); long-range forecasts are indicative; programme effects vary by context and are not additive; the tool supports decisions, it does not replace country diagnostics.
