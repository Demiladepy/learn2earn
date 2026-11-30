# Proof report: certified top-k targeting

Solver: z3 5.4.1. k = 10. All proofs took 111.4 s.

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
| South Sudan | 1 | 27% | weights {'children_scale': 0.298, 'learning_gap': 0.33, 'access_gap': 0.244, 'forecast_miss': 0.128} put it below Uganda, Niger, Nigeria... |
| Angola | 2 | 53% | weights {'children_scale': 0.308, 'learning_gap': 0.313, 'access_gap': 0.279, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Niger | 3 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.301, 'access_gap': 0.199, 'forecast_miss': 0.1} put it below Uganda, Nigeria, Pakistan... |
| Democratic Republic of Congo | 4 | needs neighbours' data too | weights {'children_scale': 0.393, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.107} put it below Uganda, Niger, Nigeria... |
| Chad | 5 | needs neighbours' data too | weights {'children_scale': 0.252, 'learning_gap': 0.298, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Liberia | 6 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.176, 'access_gap': 0.178, 'forecast_miss': 0.247} put it below Yemen, Uganda, Niger... |
| Central African Republic | 7 | needs neighbours' data too | weights {'children_scale': 0.384, 'learning_gap': 0.238, 'access_gap': 0.197, 'forecast_miss': 0.182} put it below Yemen, Uganda, Niger... |
| Nigeria | 8 | needs neighbours' data too | weights {'children_scale': 0.298, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.202} put it below Yemen, Uganda, Niger... |
| Mali | 9 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.335, 'access_gap': 0.165, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Mozambique | 10 | needs neighbours' data too | weights {'children_scale': 0.382, 'learning_gap': 0.193, 'access_gap': 0.286, 'forecast_miss': 0.139} put it below Yemen, Uganda, Niger... |
| Ethiopia | 11 | needs neighbours' data too | weights {'children_scale': 0.399, 'learning_gap': 0.348, 'access_gap': 0.15, 'forecast_miss': 0.103} put it below Yemen, Uganda, Niger... |
| Uganda | 12 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.223, 'access_gap': 0.35, 'forecast_miss': 0.227} put it below Yemen, Burundi, Niger... |
| Iraq | 13 | needs neighbours' data too | weights {'children_scale': 0.212, 'learning_gap': 0.277, 'access_gap': 0.246, 'forecast_miss': 0.265} put it below Yemen, Uganda, Benin... |
| Pakistan | 14 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.302, 'access_gap': 0.198, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Madagascar | 15 | needs neighbours' data too | weights {'children_scale': 0.384, 'learning_gap': 0.169, 'access_gap': 0.334, 'forecast_miss': 0.112} put it below Yemen, Uganda, Niger... |
| Tanzania | 16 | needs neighbours' data too | weights {'children_scale': 0.379, 'learning_gap': 0.171, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Uganda, Niger, Nigeria... |
| Sudan | 17 | needs neighbours' data too | weights {'children_scale': 0.28, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.22} put it below Yemen, Uganda, Burundi... |
| Malawi | 18 | 18% | weights {'children_scale': 0.338, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.162} put it below Yemen, South Africa, Uganda... |
| Zambia | 19 | needs neighbours' data too | weights {'children_scale': 0.378, 'learning_gap': 0.213, 'access_gap': 0.15, 'forecast_miss': 0.258} put it below Yemen, South Africa, Uganda... |
| Mauritania | 20 | 1% | weights {'children_scale': 0.2, 'learning_gap': 0.164, 'access_gap': 0.35, 'forecast_miss': 0.286} put it below Yemen, Uganda, Burundi... |
| Papua New Guinea | 21 | needs neighbours' data too | weights {'children_scale': 0.21, 'learning_gap': 0.35, 'access_gap': 0.295, 'forecast_miss': 0.145} put it below Yemen, Uganda, Benin... |
| Sierra Leone | 22 | needs neighbours' data too | weights {'children_scale': 0.4, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.1} put it below Yemen, Uganda, Benin... |
| Burkina Faso | 23 | needs neighbours' data too | weights {'children_scale': 0.2, 'learning_gap': 0.347, 'access_gap': 0.203, 'forecast_miss': 0.251} put it below Yemen, Vanuatu, Uganda... |
| Yemen | 24 | needs neighbours' data too | weights {'children_scale': 0.315, 'learning_gap': 0.338, 'access_gap': 0.242, 'forecast_miss': 0.104} put it below Uganda, Burundi, Niger... |
| Rwanda | 25 | 48% | weights {'children_scale': 0.301, 'learning_gap': 0.328, 'access_gap': 0.271, 'forecast_miss': 0.1} put it below Yemen, Uganda, Benin... |
| Guinea | 26 | needs neighbours' data too | weights {'children_scale': 0.389, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.111} put it below Yemen, Uganda, Benin... |
| Haiti | 27 | 9% | weights {'children_scale': 0.2, 'learning_gap': 0.321, 'access_gap': 0.35, 'forecast_miss': 0.129} put it below Yemen, South Africa, Vanuatu... |
| Cote d'Ivoire | 28 | 87% | weights {'children_scale': 0.386, 'learning_gap': 0.15, 'access_gap': 0.35, 'forecast_miss': 0.114} put it below Yemen, Uganda, Benin... |
| Solomon Islands | 29 | 6% | weights {'children_scale': 0.378, 'learning_gap': 0.311, 'access_gap': 0.15, 'forecast_miss': 0.16} put it below Yemen, South Africa, Vanuatu... |
| Afghanistan | 30 | 37% | weights {'children_scale': 0.4, 'learning_gap': 0.168, 'access_gap': 0.246, 'forecast_miss': 0.186} put it below Yemen, South Africa, Uganda... |
| Burundi | 31 | 28% | weights {'children_scale': 0.245, 'learning_gap': 0.15, 'access_gap': 0.305, 'forecast_miss': 0.3} put it below Yemen, Uganda, Benin... |
| Ghana | 32 | needs neighbours' data too | weights {'children_scale': 0.39, 'learning_gap': 0.35, 'access_gap': 0.16, 'forecast_miss': 0.1} put it below Yemen, Uganda, Niger... |
| Congo | 33 | 40% | weights {'children_scale': 0.392, 'learning_gap': 0.15, 'access_gap': 0.217, 'forecast_miss': 0.241} put it below Yemen, South Africa, Vietnam... |
| Senegal | 34 | 88% | weights {'children_scale': 0.4, 'learning_gap': 0.297, 'access_gap': 0.203, 'forecast_miss': 0.1} put it below Yemen, South Africa, Uganda... |
| India | 36 | 24% | weights {'children_scale': 0.4, 'learning_gap': 0.257, 'access_gap': 0.179, 'forecast_miss': 0.164} put it below Yemen, Uganda, Benin... |
| Gambia | 38 | 47% | weights {'children_scale': 0.221, 'learning_gap': 0.165, 'access_gap': 0.314, 'forecast_miss': 0.3} put it below Yemen, South Africa, Vanuatu... |
| Lebanon | 65 | 71% | weights {'children_scale': 0.2, 'learning_gap': 0.242, 'access_gap': 0.35, 'forecast_miss': 0.208} put it below Samoa, Yemen, South Africa... |
| Bosnia and Herzegovina | 87 | 99% | weights {'children_scale': 0.227, 'learning_gap': 0.35, 'access_gap': 0.15, 'forecast_miss': 0.273} put it below Samoa, Yemen, South Africa... |
