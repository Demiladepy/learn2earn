# Proof report: certified top-k targeting

Solver: z3 5.4.1. k = 10. All proofs took 173.9 s.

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
| South Sudan | 1 | 88% | weights {'children_scale': 0.398, 'learning_gap': 0.334, 'access_gap': 0.168, 'forecast_miss': 0.1} put it below Niger, Nigeria, Pakistan... |
| Angola | 2 | 80% | weights {'children_scale': 0.319, 'learning_gap': 0.309, 'access_gap': 0.15, 'forecast_miss': 0.222} put it below Niger, Nigeria, Pakistan... |
| Niger | 3 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.326, 'access_gap': 0.15, 'forecast_miss': 0.124} put it below Nigeria, Pakistan, Mali... |
| Democratic Republic of Congo | 4 | needs neighbours' data too | weights {'children_scale': 0.225, 'learning_gap': 0.165, 'access_gap': 0.31, 'forecast_miss': 0.3} put it below Uganda, Burundi, Niger... |
| Chad | 5 | needs neighbours' data too | weights {'children_scale': 0.324, 'learning_gap': 0.15, 'access_gap': 0.229, 'forecast_miss': 0.297} put it below Uganda, Niger, Nigeria... |
| Liberia | 6 | needs neighbours' data too | weights {'children_scale': 0.303, 'learning_gap': 0.289, 'access_gap': 0.254, 'forecast_miss': 0.154} put it below Uganda, Niger, Nigeria... |
| Central African Republic | 7 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.169, 'access_gap': 0.331, 'forecast_miss': 0.3} put it below Uganda, Niger, Nigeria... |
| Nigeria | 8 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.245, 'access_gap': 0.205, 'forecast_miss': 0.15} put it below Yemen, Uganda, Niger... |
| Mali | 9 | needs neighbours' data too | weights {'children_scale': 0.298, 'learning_gap': 0.315, 'access_gap': 0.21, 'forecast_miss': 0.177} put it below Yemen, Uganda, Niger... |
| Mozambique | 10 | needs neighbours' data too | weights {'children_scale': 0.395, 'learning_gap': 0.182, 'access_gap': 0.281, 'forecast_miss': 0.142} put it below Yemen, Uganda, Niger... |
| Ethiopia | 11 | needs neighbours' data too | weights {'children_scale': 0.312, 'learning_gap': 0.249, 'access_gap': 0.339, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Zambia | 12 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.324, 'access_gap': 0.176, 'forecast_miss': 0.3} put it below Yemen, Uganda, Burundi... |
| Pakistan | 13 | needs neighbours' data too | weights {'children_scale': 0.382, 'learning_gap': 0.326, 'access_gap': 0.15, 'forecast_miss': 0.142} put it below Yemen, Uganda, Niger... |
| Madagascar | 14 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.151, 'access_gap': 0.334, 'forecast_miss': 0.116} put it below Yemen, Uganda, Niger... |
| Haiti | 15 | needs neighbours' data too | weights {'children_scale': 0.331, 'learning_gap': 0.323, 'access_gap': 0.15, 'forecast_miss': 0.196} put it below Yemen, Uganda, Niger... |
| Tanzania | 16 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.17, 'access_gap': 0.33, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Uganda | 17 | needs neighbours' data too | weights {'children_scale': 0.23, 'learning_gap': 0.336, 'access_gap': 0.334, 'forecast_miss': 0.1} put it below Yemen, Vanuatu, Benin... |
| Sudan | 18 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.35, 'access_gap': 0.153, 'forecast_miss': 0.297} put it below Yemen, Vanuatu, Uganda... |
| Malawi | 19 | 18% | weights {'children_scale': 0.4, 'learning_gap': 0.304, 'access_gap': 0.162, 'forecast_miss': 0.134} put it below Yemen, South Africa, Uganda... |
| Iraq | 20 | 2% | weights {'children_scale': 0.232, 'learning_gap': 0.35, 'access_gap': 0.296, 'forecast_miss': 0.122} put it below Yemen, South Africa, Vanuatu... |
| Mauritania | 21 | 2% | weights {'children_scale': 0.269, 'learning_gap': 0.35, 'access_gap': 0.173, 'forecast_miss': 0.208} put it below Yemen, Uganda, Burundi... |
| Papua New Guinea | 22 | needs neighbours' data too | weights {'children_scale': 0.381, 'learning_gap': 0.35, 'access_gap': 0.169, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Gambia | 23 | needs neighbours' data too | weights {'children_scale': 0.206, 'learning_gap': 0.213, 'access_gap': 0.31, 'forecast_miss': 0.272} put it below Yemen, Vanuatu, Uganda... |
| Sierra Leone | 24 | needs neighbours' data too | weights {'children_scale': 0.23, 'learning_gap': 0.269, 'access_gap': 0.35, 'forecast_miss': 0.151} put it below Yemen, Uganda, Benin... |
| Burkina Faso | 25 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.294, 'forecast_miss': 0.156} put it below Yemen, Uganda, Burundi... |
| Yemen | 26 | needs neighbours' data too | weights {'children_scale': 0.353, 'learning_gap': 0.324, 'access_gap': 0.194, 'forecast_miss': 0.128} put it below Uganda, Burundi, Niger... |
| Rwanda | 27 | 49% | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, Uganda, Benin... |
| Guinea | 28 | needs neighbours' data too | weights {'children_scale': 0.258, 'learning_gap': 0.155, 'access_gap': 0.35, 'forecast_miss': 0.237} put it below Yemen, Uganda, Benin... |
| Cote d'Ivoire | 29 | 87% | weights {'children_scale': 0.253, 'learning_gap': 0.263, 'access_gap': 0.35, 'forecast_miss': 0.134} put it below Yemen, Uganda, Benin... |
| Afghanistan | 30 | 37% | weights {'children_scale': 0.4, 'learning_gap': 0.27, 'access_gap': 0.15, 'forecast_miss': 0.18} put it below Yemen, South Africa, Uganda... |
| Burundi | 31 | 28% | weights {'children_scale': 0.382, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.118} put it below Yemen, Uganda, Benin... |
| Ghana | 32 | needs neighbours' data too | weights {'children_scale': 0.315, 'learning_gap': 0.329, 'access_gap': 0.256, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Congo | 33 | 40% | weights {'children_scale': 0.371, 'learning_gap': 0.15, 'access_gap': 0.23, 'forecast_miss': 0.249} put it below Yemen, South Africa, Vanuatu... |
| Senegal | 34 | 88% | weights {'children_scale': 0.278, 'learning_gap': 0.177, 'access_gap': 0.245, 'forecast_miss': 0.3} put it below Yemen, Vanuatu, Uganda... |
| India | 36 | 26% | weights {'children_scale': 0.342, 'learning_gap': 0.248, 'access_gap': 0.31, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Solomon Islands | 38 | 52% | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, South Africa, Vanuatu... |
| Tunisia | 40 | 86% | weights {'children_scale': 0.315, 'learning_gap': 0.35, 'access_gap': 0.235, 'forecast_miss': 0.1} put it below Yemen, South Africa, Vanuatu... |
| China | 44 | 34% | weights {'children_scale': 0.3, 'learning_gap': 0.15, 'access_gap': 0.274, 'forecast_miss': 0.276} put it below Yemen, South Africa, Vietnam... |
| Lebanon | 65 | 71% | weights {'children_scale': 0.207, 'learning_gap': 0.319, 'access_gap': 0.35, 'forecast_miss': 0.123} put it below Samoa, Yemen, South Africa... |
| Bosnia and Herzegovina | 87 | 99% | weights {'children_scale': 0.228, 'learning_gap': 0.35, 'access_gap': 0.197, 'forecast_miss': 0.225} put it below Samoa, Yemen, South Africa... |
