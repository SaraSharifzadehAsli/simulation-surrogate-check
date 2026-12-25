# Emulator test results (20 repeats; 200 test plans; minutes per order)

RMSE: against the test plans' 5-replication means with the training seeds. Spearman: rank correlation with the 100-replication reference means. Mean over repeats [min, max].

| Training plans (runs) | Emulator | RMSE | Spearman | GP 90% interval coverage |
|---|---|---|---|---|
| 50 (250) | linear | 1.056 [0.774, 1.575] | 0.404 [-0.014, 0.497] |  |
| 50 (250) | quadratic | 0.358 [0.253, 0.487] | 0.854 [0.689, 0.966] |  |
| 50 (250) | gp | 0.355 [0.232, 0.458] | 0.839 [0.677, 0.932] | 0.85 [0.64, 0.94] |
| 50 (250) | mlp | 0.444 [0.294, 0.583] | 0.802 [0.665, 0.926] |  |
| 100 (500) | linear | 1.038 [0.762, 1.486] | 0.392 [-0.149, 0.503] |  |
| 100 (500) | quadratic | 0.337 [0.247, 0.453] | 0.858 [0.710, 0.945] |  |
| 100 (500) | gp | 0.273 [0.193, 0.350] | 0.847 [0.665, 0.950] | 0.88 [0.80, 0.94] |
| 100 (500) | mlp | 0.305 [0.183, 0.451] | 0.831 [0.604, 0.939] |  |
| 200 (1000) | linear | 1.034 [0.750, 1.495] | 0.398 [-0.029, 0.506] |  |
| 200 (1000) | quadratic | 0.328 [0.251, 0.444] | 0.859 [0.724, 0.947] |  |
| 200 (1000) | gp | 0.213 [0.153, 0.272] | 0.847 [0.694, 0.950] | 0.89 [0.84, 0.94] |
| 200 (1000) | mlp | 0.222 [0.168, 0.266] | 0.847 [0.698, 0.946] |  |
| 300 (1500) | linear | 1.034 [0.751, 1.495] | 0.402 [0.077, 0.499] |  |
| 300 (1500) | quadratic | 0.326 [0.253, 0.437] | 0.857 [0.719, 0.950] |  |
| 300 (1500) | gp | 0.193 [0.145, 0.246] | 0.850 [0.688, 0.949] | 0.88 [0.81, 0.94] |
| 300 (1500) | mlp | 0.194 [0.150, 0.229] | 0.852 [0.698, 0.950] |  |

Ceiling: the test plans' own 5-replication means (training seeds) have Spearman 0.849 [0.711, 0.954] with the reference means. An emulator trained on 5 seeds learns the surface of those 5 seeds, so it cannot rank much better than this however many plans it sees.
Spread of the reference means over the 200 test plans (sd): 1.146 min per order.
Common level error of the GP at 200 plans, mean(prediction - reference) per repeat: -4.31 to +8.93 min per order (it comes from the 5 training seeds and is shared by all plans).
GP at 200 plans, fitted length scales (inputs scaled to [0, 1]), median over repeats: f1 0.52, f2 0.57, f3 1.15; nugget (normalized units) median 0.0132.
Fit and predict time per emulator, mean over all fits: linear 0.00 s, quadratic 0.00 s, gp 0.35 s, mlp 1.51 s.
