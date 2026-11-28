# Proof report: certified top-k targeting

Solver: z3 5.4.1. k = 10. All proofs took 576.3 s.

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
| South Sudan | 1 | 88% | weights {'children_scale': 0.395, 'learning_gap': 0.35, 'access_gap': 0.155, 'forecast_miss': 0.1} put it below Niger, Nigeria, Pakistan... |
| Angola | 2 | 80% | weights {'children_scale': 0.29, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.21} put it below Niger, Nigeria, Pakistan... |
| Niger | 3 | needs neighbours' data too | weights {'children_scale': 0.363, 'learning_gap': 0.282, 'access_gap': 0.21, 'forecast_miss': 0.145} put it below Uganda, Nigeria, Pakistan... |
| Democratic Republic of Congo | 4 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.345, 'access_gap': 0.155, 'forecast_miss': 0.1} put it below Niger, Nigeria, Pakistan... |
| Chad | 5 | needs neighbours' data too | weights {'children_scale': 0.259, 'learning_gap': 0.35, 'access_gap': 0.291, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Liberia | 6 | needs neighbours' data too | weights {'children_scale': 0.23, 'learning_gap': 0.35, 'access_gap': 0.32, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Central African Republic | 7 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.3} put it below Uganda, Niger, Nigeria... |
| Nigeria | 8 | needs neighbours' data too | weights {'children_scale': 0.382, 'learning_gap': 0.216, 'access_gap': 0.302, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Mali | 9 | needs neighbours' data too | weights {'children_scale': 0.391, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.109} put it below Yemen, Uganda, Niger... |
| Mozambique | 10 | needs neighbours' data too | weights {'children_scale': 0.276, 'learning_gap': 0.206, 'access_gap': 0.35, 'forecast_miss': 0.168} put it below Uganda, Niger, Nigeria... |
| Ethiopia | 11 | needs neighbours' data too | weights {'children_scale': 0.291, 'learning_gap': 0.296, 'access_gap': 0.3, 'forecast_miss': 0.114} put it below Yemen, Uganda, Niger... |
| Zambia | 12 | needs neighbours' data too | weights {'children_scale': 0.291, 'learning_gap': 0.35, 'access_gap': 0.259, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Pakistan | 13 | needs neighbours' data too | weights {'children_scale': 0.269, 'learning_gap': 0.241, 'access_gap': 0.292, 'forecast_miss': 0.199} put it below Yemen, Uganda, Niger... |
| Madagascar | 14 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.172, 'access_gap': 0.328, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Haiti | 15 | needs neighbours' data too | weights {'children_scale': 0.338, 'learning_gap': 0.35, 'access_gap': 0.192, 'forecast_miss': 0.12} put it below Yemen, South Africa, Uganda... |
| Tanzania | 16 | needs neighbours' data too | weights {'children_scale': 0.399, 'learning_gap': 0.188, 'access_gap': 0.313, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Uganda | 17 | needs neighbours' data too | weights {'children_scale': 0.23, 'learning_gap': 0.336, 'access_gap': 0.334, 'forecast_miss': 0.1} put it below Yemen, Vanuatu, Benin... |
| Sudan | 18 | needs neighbours' data too | weights {'children_scale': 0.265, 'learning_gap': 0.304, 'access_gap': 0.331, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Malawi | 19 | 18% | weights {'children_scale': 0.266, 'learning_gap': 0.35, 'access_gap': 0.284, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Iraq | 20 | 2% | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| Mauritania | 21 | 2% | weights {'children_scale': 0.356, 'learning_gap': 0.337, 'access_gap': 0.207, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Papua New Guinea | 22 | needs neighbours' data too | weights {'children_scale': 0.262, 'learning_gap': 0.288, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Gambia | 23 | needs neighbours' data too | weights {'children_scale': 0.281, 'learning_gap': 0.169, 'access_gap': 0.345, 'forecast_miss': 0.206} put it below Yemen, South Africa, Vanuatu... |
| Sierra Leone | 24 | needs neighbours' data too | weights {'children_scale': 0.272, 'learning_gap': 0.157, 'access_gap': 0.271, 'forecast_miss': 0.3} put it below Yemen, Vanuatu, Uganda... |
| Burkina Faso | 25 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, Uganda, Burundi... |
| Yemen | 26 | needs neighbours' data too | weights {'children_scale': 0.353, 'learning_gap': 0.324, 'access_gap': 0.194, 'forecast_miss': 0.128} put it below Uganda, Burundi, Niger... |
| Rwanda | 27 | 49% | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, Uganda, Benin... |
| Guinea | 28 | needs neighbours' data too | weights {'children_scale': 0.258, 'learning_gap': 0.235, 'access_gap': 0.35, 'forecast_miss': 0.156} put it below Yemen, Uganda, Benin... |
| Cote d'Ivoire | 29 | 87% | weights {'children_scale': 0.237, 'learning_gap': 0.35, 'access_gap': 0.313, 'forecast_miss': 0.1} put it below Yemen, Vanuatu, Uganda... |
| Afghanistan | 30 | 37% | weights {'children_scale': 0.259, 'learning_gap': 0.31, 'access_gap': 0.331, 'forecast_miss': 0.1} put it below Yemen, South Africa, Vanuatu... |
| Burundi | 31 | 28% | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.346, 'forecast_miss': 0.104} put it below Yemen, Uganda, Benin... |
| Ghana | 32 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Congo | 33 | 40% | weights {'children_scale': 0.247, 'learning_gap': 0.15, 'access_gap': 0.303, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vanuatu... |
| Senegal | 34 | 88% | weights {'children_scale': 0.2, 'learning_gap': 0.344, 'access_gap': 0.35, 'forecast_miss': 0.106} put it below Yemen, South Africa, Vanuatu... |
| India | 36 | 26% | weights {'children_scale': 0.397, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.103} put it below Yemen, South Africa, Uganda... |
| Solomon Islands | 38 | 52% | weights {'children_scale': 0.2, 'learning_gap': 0.174, 'access_gap': 0.326, 'forecast_miss': 0.3} put it below Yemen, Vanuatu, Uganda... |
| Tunisia | 40 | 86% | weights {'children_scale': 0.289, 'learning_gap': 0.35, 'access_gap': 0.22, 'forecast_miss': 0.141} put it below Yemen, South Africa, Vanuatu... |
| China | 44 | 34% | weights {'children_scale': 0.388, 'learning_gap': 0.15, 'access_gap': 0.323, 'forecast_miss': 0.139} put it below Yemen, South Africa, Vietnam... |
| Lebanon | 65 | 71% | weights {'children_scale': 0.202, 'learning_gap': 0.35, 'access_gap': 0.348, 'forecast_miss': 0.1} put it below Samoa, Yemen, South Africa... |
| Bosnia and Herzegovina | 87 | 99% | weights {'children_scale': 0.224, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.276} put it below Samoa, Yemen, South Africa... |
