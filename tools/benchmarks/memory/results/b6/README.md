# Windows measurements

All memory values are private commit in MiB unless stated. See [method](../../../../../docs/b6-memory-benchmarks.md).

## Loaded controls, five runs per label

Browser | Idle | 1 | 5 | 10 | 20 | 50 | Closed | Recovered
--- | --- | --- | --- | --- | --- | --- | --- | ---
Firefox | 653.8 | 622.6 | 686.4 | 724.9 | 827.0 | 1121.3 | 682.8 | 612.8
Zen | 674.0 | 737.1 | 801.0 | 830.3 | 934.1 | 1239.0 | 743.4 | 664.2
Rei b5 | 677.8 | 743.5 | 812.4 | 834.0 | 941.7 | 1237.1 | 717.8 | 662.3
b6 off | 669.9 | 738.3 | 812.0 | 850.6 | 939.9 | 1243.9 | 711.1 | 643.7
Conservative | 670.1 | 734.9 | 812.8 | 836.0 | 938.4 | 1254.4 | 714.5 | 652.8
Balanced | 674.9 | 740.8 | 814.3 | 842.8 | 942.1 | 1242.9 | 695.2 | 660.5
Aggressive | 672.6 | 733.3 | 811.9 | 836.6 | 945.5 | 1251.7 | 696.4 | 642.5

Browser | Startup-ms | Switch-50-ms | Low-50 | High-50 | Sampled-peak-50
--- | --- | --- | --- | --- | ---
Firefox | 1367 | 25.0 | 1117.31 | 1130.55 | 1197.5
Zen | 1682 | 16.6 | 1233.08 | 1243.69 | 1302.6
Rei b5 | 2025 | 6.1 | 1230.73 | 1248.75 | 1308.2
b6 off | 2716 | 12.0 | 1207.01 | 1328.27 | 1335.3
Conservative | 2921 | 9.2 | 1240.65 | 1324.61 | 1325.5
Balanced | 1901 | 13.1 | 1218.04 | 1258.16 | 1308.8
Aggressive | 2817 | 5.7 | 1238.96 | 1302.09 | 1333.3

![Private commit by loaded tab count · MiB](loaded.svg)

![Absolute distance from b5 · MiB (direction in table)](overhead.svg)

## Interleaved repeat, five runs per label

Browser | Idle | 1 | 5 | 10 | 20 | 50 | Closed | Recovered | Startup-ms | Switch-50-ms
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Rei b5 | 675.1 | 788.5 | 812.6 | 842.4 | 947.4 | 1231.2 | 712.5 | 665.7 | 1893 | 3.8
b6 off | 682.1 | 760.3 | 811.5 | 835.8 | 942.2 | 1247.2 | 708.0 | 670.1 | 1962 | 8.1
Balanced | 679.2 | 746.9 | 811.4 | 835.1 | 941.5 | 1236.1 | 709.2 | 658.3 | 1856 | 5.0

## Accelerated inactivity, five runs per cell

Tabs | Mode | Loaded | Aged | Resident | Drop-% | Below-loaded-b5-%
--- | --- | --- | --- | --- | --- | ---
10 | b6 off | 999.68 | 979.43 | 10 | 2.0 | -17.4
10 | Conservative | 994.49 | 790.09 | 1 | 20.6 | 5.3
10 | Balanced | 993.78 | 769.94 | 1 | 22.5 | 7.7
10 | Aggressive | 999.63 | 769.55 | 1 | 23.0 | 7.7
20 | b6 off | 1116.3 | 1037.68 | 20 | 7.0 | -10.2
20 | Conservative | 1118.04 | 823.52 | 1 | 26.3 | 12.5
20 | Balanced | 1115.98 | 822.47 | 1 | 26.3 | 12.7
20 | Aggressive | 1116.68 | 817.0 | 1 | 26.8 | 13.2
50 | b6 off | 1480.11 | 1380.18 | 50 | 6.8 | -11.6
50 | Conservative | 1474.45 | 921.84 | 1 | 37.5 | 25.5
50 | Balanced | 1480.92 | 922.32 | 1 | 37.7 | 25.4
50 | Aggressive | 1471.82 | 919.81 | 1 | 37.5 | 25.6

![After simulated inactivity · MiB](modes.svg)

![Five workspaces with ten fixtures each · MiB](workspaces.svg)

![Bounded external allocation · MiB](external.svg)

## Selection to fixture title, milliseconds

Action | Count | Median | p95 | p99 | Max
--- | --- | --- | --- | --- | ---
Tab | 500 | 214.78 | 486.81 | 1062.91 | 1419.09
Workspace | 200 | 298.96 | 654.43 | 760.0 | 927.68
Split | 100 | 189.76 | 469.58 | 713.05 | 714.01

![Selection to restored title · ms](latency.svg)

![Minimized browser · private commit over time](hour.svg)

## Idle and matched residency, one run

Browser | Idle-CPU-% | Default-20 | Matched-5 | Resident
--- | --- | --- | --- | ---
Firefox | 3.959 | 777.7 | 772.3 | 5
Zen | 3.711 | 888.3 | 858.23 | 5
Rei b5 | 4.023 | 908.08 | 887.71 | 5
b6 off | 5.294 | 931.94 | 911.71 | 5
Balanced | 7.128 | 913.38 | 890.55 | 5

![Idle CPU · percent of one core](cpu.svg)

## Matched repeat after source rename, one run

Browser | Idle-CPU-% | Default-20 | Matched-5 | Resident
--- | --- | --- | --- | ---
Rei b5 | 2.999 | 911.62 | 887.54 | 5
b6 off | 3.336 | 908.42 | 891.05 | 5
Balanced | 3.136 | 909.65 | 890.0 | 5

## Public sites, one run. A failed check invalidates the timing.

Site | Valid | HTTP | Navigation-ms | FCP-ms
--- | --- | --- | --- | ---
Wikipedia | True | 200 | 1679 | 596
GitHub | True | 200 | 1740 | 1284
MDN | True | 200 | 652 | 560
Python | True | 200 | 520 | 451
NASA | True | 200 | 2904 | 1058
Hacker News | True | 200 | 1108 | 945
Mozilla | True | 200 | 1718 | 1187
BBC News | True | 200 | 1798 | 510
Reddit | True | 200 | 4010 | 652
YouTube | False | 200 | — | —
Excalidraw | False | 200 | — | —
Wikimedia Commons | False | 200 | — | —
