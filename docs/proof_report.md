# Proof report: certified top-k targeting

Solver: z3 5.4.1. k = 10. All proofs took 98.9 s.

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
| South Sudan | 1 | 56% | weights {'children_scale': 0.395, 'learning_gap': 0.35, 'access_gap': 0.155, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Angola | 2 | 80% | weights {'children_scale': 0.3, 'learning_gap': 0.302, 'access_gap': 0.194, 'forecast_miss': 0.204} put it below Uganda, Niger, Nigeria... |
| Niger | 3 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.291, 'access_gap': 0.17, 'forecast_miss': 0.14} put it below Uganda, Nigeria, Pakistan... |
| Democratic Republic of Congo | 4 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.313, 'access_gap': 0.187, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Chad | 5 | needs neighbours' data too | weights {'children_scale': 0.259, 'learning_gap': 0.35, 'access_gap': 0.291, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Liberia | 6 | needs neighbours' data too | weights {'children_scale': 0.368, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.132} put it below Yemen, Uganda, Niger... |
| Central African Republic | 7 | needs neighbours' data too | weights {'children_scale': 0.288, 'learning_gap': 0.278, 'access_gap': 0.244, 'forecast_miss': 0.189} put it below Yemen, Uganda, Niger... |
| Nigeria | 8 | needs neighbours' data too | weights {'children_scale': 0.395, 'learning_gap': 0.35, 'access_gap': 0.155, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Mali | 9 | needs neighbours' data too | weights {'children_scale': 0.308, 'learning_gap': 0.35, 'access_gap': 0.178, 'forecast_miss': 0.164} put it below Yemen, Uganda, Niger... |
| Mozambique | 10 | needs neighbours' data too | weights {'children_scale': 0.393, 'learning_gap': 0.157, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Ethiopia | 11 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.272, 'access_gap': 0.228, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Uganda | 12 | needs neighbours' data too | weights {'children_scale': 0.214, 'learning_gap': 0.294, 'access_gap': 0.191, 'forecast_miss': 0.3} put it below Yemen, Burundi, Niger... |
| Iraq | 13 | needs neighbours' data too | weights {'children_scale': 0.234, 'learning_gap': 0.337, 'access_gap': 0.329, 'forecast_miss': 0.1} put it below Yemen, Vanuatu, Uganda... |
| Pakistan | 14 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Madagascar | 15 | needs neighbours' data too | weights {'children_scale': 0.326, 'learning_gap': 0.233, 'access_gap': 0.341, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Tanzania | 16 | needs neighbours' data too | weights {'children_scale': 0.263, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.237} put it below Uganda, Burundi, Niger... |
| Sudan | 17 | needs neighbours' data too | weights {'children_scale': 0.309, 'learning_gap': 0.306, 'access_gap': 0.15, 'forecast_miss': 0.235} put it below Yemen, Uganda, Benin... |
| Malawi | 18 | 18% | weights {'children_scale': 0.299, 'learning_gap': 0.35, 'access_gap': 0.21, 'forecast_miss': 0.141} put it below Yemen, Uganda, Burundi... |
| Zambia | 19 | needs neighbours' data too | weights {'children_scale': 0.338, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.162} put it below Yemen, South Africa, Uganda... |
| Mauritania | 20 | 1% | weights {'children_scale': 0.283, 'learning_gap': 0.321, 'access_gap': 0.296, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Papua New Guinea | 21 | needs neighbours' data too | weights {'children_scale': 0.325, 'learning_gap': 0.158, 'access_gap': 0.314, 'forecast_miss': 0.203} put it below Yemen, Uganda, Benin... |
| Sierra Leone | 22 | needs neighbours' data too | weights {'children_scale': 0.319, 'learning_gap': 0.32, 'access_gap': 0.258, 'forecast_miss': 0.103} put it below Yemen, Uganda, Burundi... |
| Burkina Faso | 23 | needs neighbours' data too | weights {'children_scale': 0.36, 'learning_gap': 0.291, 'access_gap': 0.15, 'forecast_miss': 0.2} put it below Yemen, South Africa, Uganda... |
| Yemen | 24 | needs neighbours' data too | weights {'children_scale': 0.381, 'learning_gap': 0.35, 'access_gap': 0.169, 'forecast_miss': 0.1} put it below South Africa, Uganda, Niger... |
| Rwanda | 25 | 48% | weights {'children_scale': 0.241, 'learning_gap': 0.334, 'access_gap': 0.15, 'forecast_miss': 0.275} put it below Yemen, Uganda, Benin... |
| Guinea | 26 | needs neighbours' data too | weights {'children_scale': 0.373, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.127} put it below Yemen, Uganda, Benin... |
| Haiti | 27 | 9% | weights {'children_scale': 0.322, 'learning_gap': 0.19, 'access_gap': 0.305, 'forecast_miss': 0.183} put it below Yemen, South Africa, Vanuatu... |
| Cote d'Ivoire | 28 | 87% | weights {'children_scale': 0.4, 'learning_gap': 0.248, 'access_gap': 0.197, 'forecast_miss': 0.155} put it below Yemen, South Africa, Uganda... |
| Solomon Islands | 29 | 6% | weights {'children_scale': 0.2, 'learning_gap': 0.35, 'access_gap': 0.163, 'forecast_miss': 0.287} put it below Yemen, South Africa, Vanuatu... |
| Afghanistan | 30 | 37% | weights {'children_scale': 0.206, 'learning_gap': 0.344, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, South Africa, Vanuatu... |
| Burundi | 31 | 28% | weights {'children_scale': 0.245, 'learning_gap': 0.15, 'access_gap': 0.305, 'forecast_miss': 0.3} put it below Yemen, Uganda, Benin... |
| Ghana | 32 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.346, 'access_gap': 0.15, 'forecast_miss': 0.104} put it below Yemen, Uganda, Niger... |
| Congo | 33 | 40% | weights {'children_scale': 0.239, 'learning_gap': 0.283, 'access_gap': 0.178, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vanuatu... |
| Senegal | 34 | 88% | weights {'children_scale': 0.209, 'learning_gap': 0.271, 'access_gap': 0.219, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vanuatu... |
| India | 36 | 26% | weights {'children_scale': 0.4, 'learning_gap': 0.325, 'access_gap': 0.15, 'forecast_miss': 0.125} put it below Yemen, South Africa, Uganda... |
| Gambia | 38 | 47% | weights {'children_scale': 0.367, 'learning_gap': 0.273, 'access_gap': 0.15, 'forecast_miss': 0.21} put it below Yemen, South Africa, Vanuatu... |
| Lebanon | 65 | 71% | weights {'children_scale': 0.205, 'learning_gap': 0.345, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Samoa, Yemen, South Africa... |
| Bosnia and Herzegovina | 87 | 99% | weights {'children_scale': 0.2, 'learning_gap': 0.321, 'access_gap': 0.179, 'forecast_miss': 0.3} put it below Samoa, Yemen, South Africa... |
