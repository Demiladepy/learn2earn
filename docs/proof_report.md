# Proof report: certified top-k targeting

Solver: z3 5.4.1. k = 10. All proofs took 175.5 s.

## What is proven

For **every** weighting with weights in the ranges below summing to 1, and **every** value of each country's components inside its uncertainty interval, the 0 certified countries are in the top 10.

| Component | Weight range |
|---|---|
| children_scale | 0.20 - 0.40 |
| learning_gap | 0.15 - 0.35 |
| access_gap | 0.15 - 0.35 |
| forecast_miss | 0.10 - 0.30 |

## What is not proven

- That the intervals themselves are right. They come from data age, missing values (full range) and model intervals; see `src/m6_certify.py`.
- Anything about countries without a learning-adjusted years value: they are not ranked.
- Causal effects of any intervention.

## Independent check

Monte Carlo with 3000 random weightings and values: certified-out countries seen in a top 10: **0** (must be 0).

## Certified in

| Country | Point rank | Robustness factor |
|---|---|---|

Robustness factor: every interval could be this many times wider and the country would still be proven in.

## Uncertain

| Country | Point rank | Settles if own interval shrinks to | Counterexample |
|---|---|---|---|
| South Sudan | 1 | 27% | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Angola | 2 | 53% | weights {'children_scale': 0.259, 'learning_gap': 0.291, 'access_gap': 0.15, 'forecast_miss': 0.3} put it below Uganda, Niger, Nigeria... |
| Niger | 3 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.301, 'access_gap': 0.199, 'forecast_miss': 0.1} put it below Uganda, Nigeria, Pakistan... |
| Democratic Republic of Congo | 4 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.346, 'access_gap': 0.154, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Chad | 5 | needs neighbours' data too | weights {'children_scale': 0.252, 'learning_gap': 0.298, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Liberia | 6 | needs neighbours' data too | weights {'children_scale': 0.31, 'learning_gap': 0.257, 'access_gap': 0.25, 'forecast_miss': 0.183} put it below Uganda, Niger, Nigeria... |
| Central African Republic | 7 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.313, 'access_gap': 0.15, 'forecast_miss': 0.137} put it below Yemen, Uganda, Niger... |
| Nigeria | 8 | needs neighbours' data too | weights {'children_scale': 0.298, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.202} put it below Yemen, Uganda, Niger... |
| Mali | 9 | needs neighbours' data too | weights {'children_scale': 0.353, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.147} put it below Yemen, Uganda, Niger... |
| Mozambique | 10 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.157, 'access_gap': 0.343, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Ethiopia | 11 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.272, 'access_gap': 0.228, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Uganda | 12 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.223, 'access_gap': 0.35, 'forecast_miss': 0.227} put it below Yemen, Burundi, Niger... |
| Iraq | 13 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.319, 'access_gap': 0.15, 'forecast_miss': 0.131} put it below Yemen, South Africa, Uganda... |
| Pakistan | 14 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.344, 'access_gap': 0.15, 'forecast_miss': 0.106} put it below Uganda, Niger, Nigeria... |
| Madagascar | 15 | needs neighbours' data too | weights {'children_scale': 0.378, 'learning_gap': 0.152, 'access_gap': 0.35, 'forecast_miss': 0.12} put it below Yemen, Uganda, Niger... |
| Tanzania | 16 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.172, 'access_gap': 0.328, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Sudan | 17 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.243, 'access_gap': 0.257, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Malawi | 18 | 18% | weights {'children_scale': 0.338, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.162} put it below Yemen, South Africa, Uganda... |
| Zambia | 19 | needs neighbours' data too | weights {'children_scale': 0.226, 'learning_gap': 0.246, 'access_gap': 0.228, 'forecast_miss': 0.3} put it below Yemen, Vanuatu, Uganda... |
| Mauritania | 20 | 1% | weights {'children_scale': 0.2, 'learning_gap': 0.164, 'access_gap': 0.35, 'forecast_miss': 0.286} put it below Yemen, Uganda, Burundi... |
| Papua New Guinea | 21 | needs neighbours' data too | weights {'children_scale': 0.283, 'learning_gap': 0.328, 'access_gap': 0.2, 'forecast_miss': 0.188} put it below Yemen, Uganda, Benin... |
| Sierra Leone | 22 | needs neighbours' data too | weights {'children_scale': 0.246, 'learning_gap': 0.35, 'access_gap': 0.266, 'forecast_miss': 0.138} put it below Yemen, Uganda, Benin... |
| Burkina Faso | 23 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.274, 'access_gap': 0.226, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Yemen | 24 | needs neighbours' data too | weights {'children_scale': 0.315, 'learning_gap': 0.338, 'access_gap': 0.242, 'forecast_miss': 0.104} put it below Uganda, Burundi, Niger... |
| Rwanda | 25 | 48% | weights {'children_scale': 0.237, 'learning_gap': 0.331, 'access_gap': 0.302, 'forecast_miss': 0.13} put it below Yemen, Uganda, Benin... |
| Guinea | 26 | needs neighbours' data too | weights {'children_scale': 0.295, 'learning_gap': 0.35, 'access_gap': 0.184, 'forecast_miss': 0.171} put it below Yemen, South Africa, Vanuatu... |
| Haiti | 27 | 9% | weights {'children_scale': 0.249, 'learning_gap': 0.305, 'access_gap': 0.15, 'forecast_miss': 0.296} put it below Yemen, South Africa, Vanuatu... |
| Cote d'Ivoire | 28 | 87% | weights {'children_scale': 0.254, 'learning_gap': 0.155, 'access_gap': 0.291, 'forecast_miss': 0.3} put it below Yemen, Vanuatu, Uganda... |
| Solomon Islands | 29 | 6% | weights {'children_scale': 0.208, 'learning_gap': 0.292, 'access_gap': 0.2, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vanuatu... |
| Afghanistan | 30 | 37% | weights {'children_scale': 0.377, 'learning_gap': 0.342, 'access_gap': 0.181, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Burundi | 31 | 28% | weights {'children_scale': 0.204, 'learning_gap': 0.15, 'access_gap': 0.346, 'forecast_miss': 0.3} put it below Yemen, Uganda, Benin... |
| Ghana | 32 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Congo | 33 | 40% | weights {'children_scale': 0.4, 'learning_gap': 0.336, 'access_gap': 0.164, 'forecast_miss': 0.1} put it below Yemen, South Africa, Vanuatu... |
| Senegal | 34 | 88% | weights {'children_scale': 0.38, 'learning_gap': 0.158, 'access_gap': 0.269, 'forecast_miss': 0.193} put it below Yemen, Uganda, Benin... |
| India | 36 | 24% | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Gambia | 38 | 47% | weights {'children_scale': 0.222, 'learning_gap': 0.151, 'access_gap': 0.327, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vietnam... |
| Lebanon | 65 | 71% | weights {'children_scale': 0.272, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.228} put it below Samoa, Yemen, South Africa... |
| Bosnia and Herzegovina | 87 | 99% | weights {'children_scale': 0.2, 'learning_gap': 0.35, 'access_gap': 0.224, 'forecast_miss': 0.226} put it below Samoa, Yemen, South Africa... |
