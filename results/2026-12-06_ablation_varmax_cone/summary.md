# Ablation: ablation_varmax_cone

Source `results/2026-12-05_hw_varmax_noinput_clockless`, board 28D025075881B72E, k = 10 per block, scope cone, levels 0,1, 31 knockouts measured, 720 evaluations.

## Baseline (original circuit)

| Metric | n | mean | sd | min | max | 2nd half − 1st half | detectable Δ (k) |
|---|---|---|---|---|---|---|---|
| var10k | 100 | 797.11 | 19.26 | 752.74 | 849.47 | -9.13 | 20.88 (2.6 %) |
| var250k | 100 | 763.38 | 221.93 | 414.42 | 1135.19 | +98.16 | 240.67 (31.5 %) |
| adc1_mv | 100 | 1736.68 | 7.68 | 1718.50 | 1757.50 | +0.45 | 8.33 (0.5 %) |
| edges_per_ms | 100 | 17194.61 | 51.23 | 17061.62 | 17305.99 | -24.56 | 55.56 (0.3 %) |
| duty | 100 | 0.72 | 0.00 | 0.72 | 0.72 | +0.00 | 0.00 (0.0 %) |

Sham knockouts (original re-uploaded): 3; with p < 0.05 on var10k: 0, on edges_per_ms: 1 (expected ≈ 5 %).

## Class `core`: 7 knockouts, 7 with a significant effect (q < 0.05 on any metric)

| Knockout | Change | var10k ko / ref | Δ % | q | edges/ms ko / ref | Δ % | q | ADC1 mV ko / ref | significant | carry-over |
|---|---|---|---|---|---|---|---|---|---|---|
| conn_6_0_A | A <- E cut | 0.6 / 780.5 | -99.9 | 0.000 | 0.0 / 17104.1 | -100.0 | 0.000 | 4 / 1738 | var10k,var250k,adc1_mv,edges_per_ms,duty | edges_per_ms |
| node_7_0_c0 | const 0 | 0.7 / 790.2 | -99.9 | 0.000 | 0.0 / 17066.8 | -100.0 | 0.000 | 4 / 1741 | var10k,var250k,adc1_mv,edges_per_ms,duty | – |
| conn_7_0_A | A <- W cut | 0.0 / 794.6 | -100.0 | 0.000 | 0.0 / 17100.8 | -100.0 | 0.000 | 3300 / 1736 | var10k,var250k,adc1_mv,edges_per_ms,duty | duty |
| conn_6_0_B | B <- N cut | 743.8 / 785.2 | -5.3 | 0.000 | 15665.1 / 17090.6 | -8.3 | 0.000 | 1715 / 1738 | var10k,adc1_mv,edges_per_ms | duty |
| node_6_0_c0 | const 0 | 0.7 / 786.1 | -99.9 | 0.000 | 0.0 / 17073.7 | -100.0 | 0.000 | 4 / 1738 | var10k,var250k,adc1_mv,edges_per_ms,duty | var250k,edges_per_ms |
| node_7_0_c1 | const 1 | 0.0 / 780.5 | -100.0 | 0.000 | 0.0 / 17054.5 | -100.0 | 0.000 | 3300 / 1735 | var10k,var250k,adc1_mv,edges_per_ms,duty | duty |
| node_6_0_c1 | const 1 | 0.0 / 788.4 | -100.0 | 0.000 | 0.0 / 17034.7 | -100.0 | 0.000 | 3300 / 1737 | var10k,var250k,adc1_mv,edges_per_ms,duty | duty |

## Class `dead`: 21 knockouts, 11 with a significant effect (q < 0.05 on any metric)

| Knockout | Change | var10k ko / ref | Δ % | q | edges/ms ko / ref | Δ % | q | ADC1 mV ko / ref | significant | carry-over |
|---|---|---|---|---|---|---|---|---|---|---|
| node_6_3_c0 | const 0 | 793.5 / 788.5 | +0.6 | 0.737 | 17151.3 / 17168.9 | -0.1 | 0.462 | 1739 / 1740 | – | – |
| conn_6_1_A | A <- S cut | 722.3 / 781.6 | -7.6 | 0.000 | 15163.5 / 17157.0 | -11.6 | 0.000 | 1721 / 1739 | var10k,adc1_mv,edges_per_ms,duty | duty |
| node_5_1_c1 | const 1 | 726.0 / 783.5 | -7.3 | 0.000 | 15431.1 / 17146.7 | -10.0 | 0.000 | 1718 / 1736 | var10k,var250k,adc1_mv,edges_per_ms,duty | – |
| node_5_1_c0 | const 0 | 797.9 / 791.4 | +0.8 | 0.720 | 17185.7 / 17147.5 | +0.2 | 0.069 | 1739 / 1736 | var250k | – |
| node_5_3_c1 | const 1 | 800.6 / 796.7 | +0.5 | 0.761 | 17114.4 / 17121.4 | -0.0 | 0.778 | 1737 / 1736 | – | edges_per_ms |
| node_5_0_c1 | const 1 | 787.6 / 788.0 | -0.1 | 0.956 | 16970.4 / 17102.5 | -0.8 | 0.000 | 1739 / 1737 | var250k,edges_per_ms,duty | var250k |
| conn_6_3_B | B <- own cut | 790.9 / 788.2 | +0.3 | 0.761 | 17097.2 / 17073.8 | +0.1 | 0.079 | 1742 / 1740 | – | duty |
| conn_5_2_A | A <- own cut | 786.7 / 792.2 | -0.7 | 0.735 | 17058.5 / 17074.1 | -0.1 | 0.470 | 1740 / 1739 | – | – |
| node_6_3_c1 | const 1 | 782.7 / 787.6 | -0.6 | 0.735 | 17116.1 / 17120.3 | -0.0 | 0.799 | 1737 / 1735 | – | – |
| conn_6_1_B | B <- W cut | 770.4 / 790.0 | -2.5 | 0.028 | 16955.3 / 17111.2 | -0.9 | 0.000 | 1737 / 1739 | var10k,var250k,edges_per_ms | duty |
| conn_5_1_B | B <- N cut | 789.1 / 791.3 | -0.3 | 0.795 | 17097.6 / 17108.6 | -0.1 | 0.566 | 1736 / 1738 | – | var250k |
| node_5_0_c0 | const 0 | 788.9 / 784.8 | +0.5 | 0.737 | 16948.9 / 17090.5 | -0.8 | 0.000 | 1738 / 1739 | var250k,edges_per_ms,duty | var250k,edges_per_ms,duty |
| node_5_2_c1 | const 1 | 792.2 / 786.6 | +0.7 | 0.735 | 17056.9 / 17058.1 | -0.0 | 0.949 | 1736 / 1739 | – | edges_per_ms |
| node_5_3_c0 | const 0 | 785.4 / 788.7 | -0.4 | 0.761 | 17101.6 / 17096.6 | +0.0 | 0.778 | 1740 / 1738 | – | – |
| conn_5_1_A | A <- S cut | 788.3 / 783.2 | +0.7 | 0.735 | 17105.1 / 17070.3 | +0.2 | 0.036 | 1744 / 1738 | adc1_mv,edges_per_ms | duty |
| conn_5_2_B | B <- N cut | 789.9 / 785.5 | +0.6 | 0.735 | 17094.4 / 17038.9 | +0.3 | 0.010 | 1739 / 1737 | var250k,edges_per_ms | var250k |
| node_6_1_c0 | const 0 | 715.4 / 790.3 | -9.5 | 0.000 | 15042.4 / 16999.7 | -11.5 | 0.000 | 1722 / 1740 | var10k,adc1_mv,edges_per_ms,duty | duty |
| node_6_1_c1 | const 1 | 739.6 / 790.3 | -6.4 | 0.000 | 15689.6 / 17039.8 | -7.9 | 0.000 | 1721 / 1740 | var10k,adc1_mv,edges_per_ms,duty | var250k,edges_per_ms |
| conn_5_0_A | A <- E cut | 772.7 / 782.6 | -1.3 | 0.579 | 16910.3 / 17054.6 | -0.8 | 0.000 | 1735 / 1734 | edges_per_ms,duty | – |
| conn_5_3_B | B <- E cut | 788.1 / 786.3 | +0.2 | 0.858 | 17032.5 / 17017.3 | +0.1 | 0.405 | 1733 / 1732 | – | – |
| node_5_2_c0 | const 0 | 787.2 / 790.5 | -0.4 | 0.737 | 16983.7 / 17012.2 | -0.2 | 0.137 | 1738 / 1735 | – | – |

