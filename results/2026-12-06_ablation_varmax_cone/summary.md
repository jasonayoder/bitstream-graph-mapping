# Ablation: ablation_varmax_cone

Source `results/2026-12-05_hw_varmax_noinput_clockless`, board 28D025075881B72E, k = 10 per block, 31 knockouts measured, 720 evaluations.

## Baseline (original circuit)

| Metric | n | mean | sd | min | max | 2nd half − 1st half | detectable Δ at this k |
|---|---|---|---|---|---|---|---|
| var10k | 100 | 797.11 | 19.26 | 752.74 | 849.47 | -9.13 | 20.88 (2.62 %) |
| var250k | 100 | 763.38 | 221.93 | 414.42 | 1135.19 | +98.16 | 240.67 (31.53 %) |
| adc1_mv | 100 | 1736.68 | 7.68 | 1718.50 | 1757.50 | +0.45 | 8.33 (0.48 %) |
| edges_per_ms | 100 | 17194.61 | 51.23 | 17061.62 | 17305.99 | -24.56 | 55.56 (0.32 %) |
| duty | 100 | 0.72 | 0.00 | 0.72 | 0.72 | +0.00 | 0.00 (0.04 %) |

Largest sham change (effect floor): var10k 0.80 %, edges_per_ms 0.26 %. Sham knockouts (original re-uploaded): 3; p < 0.05 on var10k: 0, on edges_per_ms: 1 (about 5 % expected by chance).

### Class `core`: 7 knockouts, 7 with an effect (q < 0.05 and larger than every sham, on var10k or edges_per_ms)

| Knockout | Change | n | var10k ko / ref | Δ % | p | edges/ms ko / ref | Δ % | p | ADC1 mV ko / ref | EFFECT (q < 0.05 and > shams) | q < 0.05 only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| conn_6_0_A | A <- E cut | 10 | 0.6 / 780.5 | -99.92 | 0.0001 | 0.0 / 17104.1 | -100.00 | 0.0001 | 4 / 1738 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| node_7_0_c0 | const 0 | 10 | 0.7 / 790.2 | -99.92 | 0.0001 | 0.0 / 17066.8 | -100.00 | 0.0001 | 4 / 1741 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| conn_7_0_A | A <- W cut | 10 | 0.0 / 794.6 | -100.00 | 0.0001 | 0.0 / 17100.8 | -100.00 | 0.0001 | 3300 / 1736 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| conn_6_0_B | B <- N cut | 10 | 743.8 / 785.2 | -5.28 | 0.0001 | 15665.1 / 17090.6 | -8.34 | 0.0001 | 1715 / 1738 | var10k,edges_per_ms | var10k,adc1_mv,edges_per_ms |
| node_6_0_c0 | const 0 | 10 | 0.7 / 786.1 | -99.91 | 0.0001 | 0.0 / 17073.7 | -100.00 | 0.0001 | 4 / 1738 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| node_7_0_c1 | const 1 | 10 | 0.0 / 780.5 | -100.00 | 0.0001 | 0.0 / 17054.5 | -100.00 | 0.0001 | 3300 / 1735 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| node_6_0_c1 | const 1 | 10 | 0.0 / 788.4 | -100.00 | 0.0001 | 0.0 / 17034.7 | -100.00 | 0.0001 | 3300 / 1737 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |

### Class `dead`: 21 knockouts, 9 with an effect (q < 0.05 and larger than every sham, on var10k or edges_per_ms)

| Knockout | Change | n | var10k ko / ref | Δ % | p | edges/ms ko / ref | Δ % | p | ADC1 mV ko / ref | EFFECT (q < 0.05 and > shams) | q < 0.05 only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| node_6_3_c0 | const 0 | 10 | 793.5 / 788.5 | +0.64 | 0.5692 | 17151.3 / 17168.9 | -0.10 | 0.3628 | 1739 / 1740 | – | – |
| conn_6_1_A | A <- S cut | 10 | 722.3 / 781.6 | -7.59 | 0.0001 | 15163.5 / 17157.0 | -11.62 | 0.0001 | 1721 / 1739 | var10k,edges_per_ms | var10k,adc1_mv,edges_per_ms,duty |
| node_5_1_c1 | const 1 | 10 | 726.0 / 783.5 | -7.33 | 0.0001 | 15431.1 / 17146.7 | -10.01 | 0.0001 | 1718 / 1736 | var10k,edges_per_ms | var10k,var250k,adc1_mv,edges_per_ms,duty |
| node_5_1_c0 | const 0 | 10 | 797.9 / 791.4 | +0.82 | 0.3602 | 17185.7 / 17147.5 | +0.22 | 0.0445 | 1739 / 1736 | – | var250k |
| node_5_3_c1 | const 1 | 10 | 800.6 / 796.7 | +0.49 | 0.6290 | 17114.4 / 17121.4 | -0.04 | 0.6963 | 1737 / 1736 | – | – |
| node_5_0_c1 | const 1 | 10 | 787.6 / 788.0 | -0.06 | 0.9555 | 16970.4 / 17102.5 | -0.77 | 0.0001 | 1739 / 1737 | edges_per_ms | var250k,edges_per_ms,duty |
| conn_6_3_B | B <- own cut | 10 | 790.9 / 788.2 | +0.35 | 0.6795 | 17097.2 / 17073.8 | +0.14 | 0.0539 | 1742 / 1740 | – | – |
| conn_5_2_A | A <- own cut | 10 | 786.7 / 792.2 | -0.69 | 0.4990 | 17058.5 / 17074.1 | -0.09 | 0.3865 | 1740 / 1739 | – | – |
| node_6_3_c1 | const 1 | 10 | 782.7 / 787.6 | -0.62 | 0.4851 | 17116.1 / 17120.3 | -0.02 | 0.7709 | 1737 / 1735 | – | – |
| conn_6_1_B | B <- W cut | 10 | 770.4 / 790.0 | -2.47 | 0.0118 | 16955.3 / 17111.2 | -0.91 | 0.0001 | 1737 / 1739 | var10k,edges_per_ms | var10k,var250k,edges_per_ms |
| conn_5_1_B | B <- N cut | 10 | 789.1 / 791.3 | -0.28 | 0.7378 | 17097.6 / 17108.6 | -0.06 | 0.4852 | 1736 / 1738 | – | – |
| node_5_0_c0 | const 0 | 10 | 788.9 / 784.8 | +0.52 | 0.5633 | 16948.9 / 17090.5 | -0.83 | 0.0001 | 1738 / 1739 | edges_per_ms | var250k,edges_per_ms,duty |
| node_5_2_c1 | const 1 | 10 | 792.2 / 786.6 | +0.72 | 0.4972 | 17056.9 / 17058.1 | -0.01 | 0.9485 | 1736 / 1739 | – | – |
| node_5_3_c0 | const 0 | 10 | 785.4 / 788.7 | -0.42 | 0.6696 | 17101.6 / 17096.6 | +0.03 | 0.7220 | 1740 / 1738 | – | – |
| conn_5_1_A | A <- S cut | 10 | 788.3 / 783.2 | +0.65 | 0.4044 | 17105.1 / 17070.3 | +0.20 | 0.0220 | 1744 / 1738 | – | adc1_mv,edges_per_ms |
| conn_5_2_B | B <- N cut | 10 | 789.9 / 785.5 | +0.56 | 0.4759 | 17094.4 / 17038.9 | +0.33 | 0.0058 | 1739 / 1737 | edges_per_ms | var250k,edges_per_ms |
| node_6_1_c0 | const 0 | 10 | 715.4 / 790.3 | -9.48 | 0.0001 | 15042.4 / 16999.7 | -11.51 | 0.0001 | 1722 / 1740 | var10k,edges_per_ms | var10k,adc1_mv,edges_per_ms,duty |
| node_6_1_c1 | const 1 | 10 | 739.6 / 790.3 | -6.42 | 0.0001 | 15689.6 / 17039.8 | -7.92 | 0.0001 | 1721 / 1740 | var10k,edges_per_ms | var10k,adc1_mv,edges_per_ms,duty |
| conn_5_0_A | A <- E cut | 10 | 772.7 / 782.6 | -1.26 | 0.2688 | 16910.3 / 17054.6 | -0.85 | 0.0001 | 1735 / 1734 | edges_per_ms | edges_per_ms,duty |
| conn_5_3_B | B <- E cut | 10 | 788.1 / 786.3 | +0.22 | 0.8272 | 17032.5 / 17017.3 | +0.09 | 0.3036 | 1733 / 1732 | – | – |
| node_5_2_c0 | const 0 | 10 | 787.2 / 790.5 | -0.41 | 0.5792 | 16983.7 / 17012.2 | -0.17 | 0.0981 | 1738 / 1735 | – | – |

