# Measurements by workload

Median (min–max). Positive change means lower. A dash indicates unavailable data.
CPU is the observed delta between samples with equal process counts. Process churn may bias it.

## Default settings

### Private working set (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 318.5 (314.8–358.4) | 380.6 (353.8–392.5) | 378.5 (376.2–379.9) | 378.1 (376.6–395.3) | +0.1% |
| idle | 408.5 (404.8–412.3) | 422.6 (419.8–428.8) | 422.2 (419.3–425.5) | 415.3 (412.0–422.0) | +1.6% |
| 1 | 372.5 (369.8–372.9) | 396.8 (393.8–396.9) | 398.5 (398.0–401.4) | 414.1 (152.8–429.6) | -3.9% |
| 5 | 427.1 (422.8–430.6) | 452.2 (448.9–453.1) | 450.1 (86.9–450.8) | 458.9 (286.2–466.5) | -1.9% |
| 10 | 442.4 (438.0–448.9) | 457.7 (456.9–459.0) | 458.1 (260.7–462.3) | 456.0 (303.6–465.6) | +0.5% |
| 20 | 501.0 (498.8–503.3) | 532.6 (526.3–541.3) | 523.8 (333.0–531.0) | 504.5 (126.5–508.5) | +3.7% |
| 50 | 664.3 (657.2–665.2) | 645.8 (173.5–672.3) | 174.6 (155.4–653.6) | 552.1 (154.2–772.5) | -216.2% |
| closed | 490.7 (480.9–497.9) | 466.7 (303.0–487.5) | 310.1 (273.9–480.9) | 264.2 (201.8–295.8) | +14.8% |

### Private commit (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 521.4 (509.4–589.4) | 631.2 (605.1–646.1) | 629.9 (626.5–637.0) | 638.1 (633.5–643.1) | -1.3% |
| idle | 630.3 (629.7–636.2) | 671.6 (669.7–679.0) | 669.8 (666.7–673.8) | 672.1 (667.1–677.8) | -0.4% |
| 1 | 612.1 (608.4–613.6) | 726.5 (724.2–729.8) | 726.7 (726.3–728.7) | 735.3 (730.5–756.9) | -1.2% |
| 5 | 684.6 (684.2–689.3) | 801.1 (797.9–804.5) | 801.7 (800.7–802.8) | 808.9 (808.2–816.8) | -0.9% |
| 10 | 722.1 (721.7–728.6) | 830.3 (828.4–831.0) | 829.7 (825.2–836.3) | 828.1 (828.1–838.8) | +0.2% |
| 20 | 821.1 (816.7–823.7) | 941.1 (935.6–943.4) | 934.4 (914.5–939.8) | 907.2 (905.9–913.5) | +2.9% |
| 50 | 1125.8 (1121.4–1126.6) | 1215.3 (1195.0–1215.9) | 1204.9 (1194.7–1242.9) | 1305.3 (1267.8–1315.6) | -8.3% |
| closed | 678.5 (675.6–682.5) | 699.3 (694.6–710.6) | 710.0 (695.1–712.1) | 666.2 (654.1–666.8) | +6.2% |

### Sampled peak private commit (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 521.4 (509.4–589.4) | 631.2 (605.1–646.1) | 629.9 (626.5–637.0) | 638.1 (633.5–643.1) | -1.3% |
| idle | 720.5 (706.9–735.7) | 749.9 (722.6–752.1) | 716.6 (703.1–717.8) | 710.0 (693.5–725.0) | +0.9% |
| 1 | 669.6 (669.1–677.6) | 780.4 (779.9–783.0) | 779.4 (778.4–782.9) | 790.2 (787.6–805.3) | -1.4% |
| 5 | 706.6 (689.3–707.5) | 831.0 (827.9–834.1) | 803.9 (801.7–807.1) | 809.6 (808.2–828.4) | -0.7% |
| 10 | 744.3 (744.0–745.7) | 855.6 (852.6–858.3) | 854.8 (838.0–860.0) | 859.5 (857.5–871.0) | -0.5% |
| 20 | 843.0 (832.9–843.8) | 952.5 (949.8–956.3) | 959.3 (948.8–964.0) | 947.6 (937.8–957.3) | +1.2% |
| 50 | 1171.9 (1170.1–1179.1) | 1302.7 (1287.9–1367.7) | 1291.0 (1254.8–1295.7) | 1305.3 (1271.1–1315.6) | -1.1% |
| closed | 682.5 (682.3–684.7) | 724.1 (704.7–750.6) | 724.3 (723.7–751.4) | 714.3 (706.3–724.8) | +1.4% |

### Process CPU (% of one core)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| idle | 52.7 (43.5–66.7) | 30.3 (28.9–33.7) | 39.9 (35.7–59.8) | 39.5 (33.2–40.8) | +1.2% |
| 10 | 4.1 (4.1–5.3) | 5.6 (4.5–6.0) | 4.9 (1.1–6.4) | 3.0 (2.2–5.3) | +39.3% |
| 20 | 17.6 (16.9–19.7) | 14.2 (13.9–16.6) | 14.8 (4.4–19.4) | 4.0 (1.9–6.0) | +72.7% |
| 50 | 9.7 (6.4–21.3) | 10.9 (3.7–13.2) | 8.9 (4.9–48.7) | 54.9 (19.0–56.9) | -517.5% |
| closed | 37.4 (26.1–51.6) | 37.6 (34.5–44.6) | 49.0 (31.0–50.1) | 32.9 (23.7–48.5) | +32.8% |

### Batch load (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| 1 | 252.0 (237.0–267.0) | 236.0 (235.0–240.0) | 243.0 (241.0–283.0) | 375.0 (241.0–395.0) | -54.3% |
| 5 | 256.0 (240.0–270.0) | 249.0 (238.0–251.0) | 268.0 (259.0–407.0) | 351.0 (267.0–400.0) | -31.0% |
| 10 | 253.0 (248.0–291.0) | 249.0 (246.0–250.0) | 267.0 (263.0–391.0) | 339.0 (270.0–416.0) | -27.0% |
| 20 | 295.0 (294.0–376.0) | 315.0 (306.0–322.0) | 400.0 (373.0–615.0) | 589.0 (391.0–658.0) | -47.2% |
| 50 | 690.0 (594.0–737.0) | 584.0 (562.0–586.0) | 870.0 (852.0–1310.0) | 1109.0 (986.0–1677.0) | -27.5% |

### Switch to second animation frame (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| 1 | 31.0 (19.4–31.4) | 27.5 (26.1–29.6) | 19.6 (17.6–20.6) | 25.4 (22.7–28.0) | -29.7% |
| 5 | 20.9 (19.7–28.5) | 23.7 (20.1–26.1) | 30.4 (27.7–31.5) | 23.7 (17.3–27.5) | +22.2% |
| 10 | 27.9 (20.0–30.0) | 22.2 (21.1–29.6) | 19.2 (11.2–26.5) | 27.8 (20.3–29.5) | -45.0% |
| 20 | 22.2 (21.4–23.8) | 23.4 (18.9–30.3) | 21.8 (3.1–22.5) | 15.1 (14.9–19.7) | +30.7% |
| 50 | 24.2 (17.9–28.8) | 21.0 (18.1–23.6) | 15.9 (3.3–22.8) | 17.9 (14.5–20.7) | -12.6% |

### Startup to automation (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 1380.0 (1376.0–1903.0) | 1804.0 (1741.0–1860.0) | 2296.0 (2121.0–2488.0) | 2699.0 (2657.0–3223.0) | -17.6% |

## Matched settings

### Private working set (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 263.4 (259.5–269.2) | 314.1 (313.1–314.6) | 321.4 (309.9–328.9) | 365.1 (351.7–379.0) | -13.6% |
| idle | 383.8 (383.5–384.5) | 370.1 (368.2–376.9) | 358.3 (173.7–359.0) | 362.1 (38.7–363.6) | -1.1% |
| 1 | 343.3 (340.5–343.9) | 354.1 (350.8–466.9) | 343.6 (247.2–344.1) | 356.0 (170.6–362.6) | -3.6% |
| 5 | 384.9 (384.1–385.4) | 406.5 (405.3–407.6) | 400.2 (309.5–400.2) | 263.3 (140.3–410.9) | +34.2% |
| 10 | 403.3 (396.1–409.4) | 419.6 (416.3–422.3) | 411.7 (327.6–413.4) | 286.2 (252.8–416.1) | +30.5% |
| 20 | 468.5 (459.4–482.0) | 489.5 (481.6–494.1) | 481.0 (400.2–481.1) | 313.2 (113.7–396.3) | +34.9% |
| 50 | 631.7 (617.7–637.2) | 661.0 (646.2–714.9) | 717.8 (620.0–753.6) | 447.5 (352.7–542.6) | +37.7% |
| closed | 463.8 (436.0–533.6) | 448.7 (437.3–492.9) | 390.9 (332.8–398.8) | 269.6 (16.2–317.7) | +31.0% |

### Private commit (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 443.0 (439.3–448.1) | 534.1 (527.4–535.0) | 560.5 (540.4–578.7) | 617.1 (598.9–632.6) | -10.1% |
| idle | 595.8 (594.9–596.6) | 611.9 (593.6–619.7) | 601.5 (598.8–602.7) | 610.8 (606.0–613.2) | -1.5% |
| 1 | 573.0 (561.6–575.0) | 685.6 (678.4–800.7) | 676.2 (674.7–680.9) | 679.5 (667.8–687.6) | -0.5% |
| 5 | 620.7 (620.5–627.7) | 751.0 (750.7–751.8) | 748.8 (747.0–751.4) | 759.0 (735.1–761.2) | -1.4% |
| 10 | 670.2 (656.5–670.7) | 788.2 (785.0–789.7) | 781.5 (779.4–781.9) | 779.2 (771.8–780.7) | +0.3% |
| 20 | 778.4 (757.2–780.8) | 892.0 (880.8–894.9) | 884.1 (882.6–885.0) | 856.2 (855.0–899.2) | +3.2% |
| 50 | 1080.5 (1061.6–1094.6) | 1210.4 (1191.4–1266.6) | 1253.8 (1224.7–1287.0) | 1276.4 (1269.4–1286.2) | -1.8% |
| closed | 652.8 (613.2–708.3) | 683.3 (677.5–719.5) | 624.6 (620.8–636.2) | 634.1 (600.7–651.2) | -1.5% |

### Sampled peak private commit (MiB)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 443.0 (439.3–448.1) | 534.1 (527.4–535.0) | 560.5 (540.4–578.7) | 617.1 (598.9–632.6) | -10.1% |
| idle | 619.2 (610.2–648.4) | 688.8 (644.3–694.0) | 646.2 (635.6–665.2) | 637.7 (620.8–642.9) | +1.3% |
| 1 | 641.7 (638.6–645.1) | 731.7 (724.2–817.9) | 722.8 (720.4–722.9) | 739.3 (724.8–740.0) | -2.3% |
| 5 | 652.7 (648.6–656.6) | 786.0 (774.6–787.3) | 752.5 (750.8–779.6) | 759.5 (751.7–761.2) | -0.9% |
| 10 | 680.3 (677.4–681.5) | 806.3 (804.7–808.9) | 804.9 (803.6–805.2) | 798.9 (791.4–801.0) | +0.8% |
| 20 | 780.8 (779.5–799.8) | 912.2 (897.8–915.2) | 909.6 (906.7–912.8) | 898.3 (891.9–899.2) | +1.2% |
| 50 | 1133.2 (1105.9–1136.3) | 1255.4 (1236.8–1266.6) | 1253.8 (1236.3–1287.0) | 1286.2 (1276.4–1287.5) | -2.6% |
| closed | 652.8 (638.8–708.3) | 683.3 (680.7–719.5) | 683.3 (665.7–686.7) | 634.1 (602.8–651.2) | +7.2% |

### Process CPU (% of one core)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| idle | — | — | 32.2 (27.5–34.7) | 27.6 (21.0–33.3) | +14.3% |
| 10 | 3.0 (3.0–3.4) | 2.2 (2.2–3.4) | 4.5 (3.0–6.0) | 4.0 (3.0–5.0) | +10.8% |
| 20 | 21.2 (15.9–27.4) | 15.8 (12.2–16.3) | 22.8 (17.5–26.1) | 9.8 (6.2–30.3) | +57.1% |
| 50 | 5.9 (3.0–6.7) | 10.3 (1.8–14.5) | 25.4 (14.0–35.6) | 89.9 (70.3–93.3) | -253.9% |
| closed | 40.0 (38.6–40.9) | 29.4 (28.7–35.3) | 21.8 (18.4–33.8) | 30.0 (18.1–33.8) | -37.7% |

### Batch load (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| 1 | 262.0 (116.0–302.0) | 341.0 (326.0–343.0) | 379.0 (345.0–384.0) | 545.0 (369.0–768.0) | -43.8% |
| 5 | 291.0 (287.0–306.0) | 280.0 (276.0–288.0) | 306.0 (302.0–367.0) | 528.0 (359.0–824.0) | -72.5% |
| 10 | 322.0 (321.0–335.0) | 298.0 (293.0–302.0) | 371.0 (368.0–384.0) | 471.0 (393.0–684.0) | -27.0% |
| 20 | 456.0 (449.0–496.0) | 476.0 (453.0–477.0) | 564.0 (547.0–571.0) | 994.0 (709.0–1069.0) | -76.2% |
| 50 | 975.0 (950.0–1010.0) | 1037.0 (1016.0–1055.0) | 1385.0 (1347.0–1388.0) | 2874.0 (1842.0–4310.0) | -107.5% |

### Switch to second animation frame (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| 1 | 29.5 (16.4–31.0) | 18.8 (17.5–28.8) | 25.3 (18.8–25.3) | 22.5 (18.3–27.4) | +10.8% |
| 5 | 22.8 (16.5–30.5) | 19.7 (19.4–23.9) | 29.0 (24.1–29.4) | 22.3 (22.2–26.7) | +22.9% |
| 10 | 28.8 (21.3–29.4) | 29.0 (22.8–29.8) | 23.5 (16.2–30.4) | 15.5 (0.5–15.6) | +33.8% |
| 20 | 30.2 (22.4–34.3) | 16.3 (3.3–22.1) | 4.9 (4.8–7.6) | 8.8 (5.2–16.8) | -79.9% |
| 50 | 26.1 (20.7–26.2) | 17.3 (17.1–29.4) | 14.9 (13.7–17.5) | 4.7 (3.9–6.1) | +68.6% |

### Startup to automation (ms)

| Phase | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 | b5 reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| startup | 958.0 (936.0–1027.0) | 1292.0 (1225.0–1320.0) | 1601.0 (1594.0–1617.0) | 2984.0 (2772.0–2997.0) | -86.4% |

## Hardware overhead relative to b5 defaults

| Phase | Commit (MiB) | Change vs default | CPU (% core) | Default CPU |
|---|---:|---:|---:|---:|
| idle | 590.1 | -12.2% | 94.7 (84.8–108.1) | 39.5 (33.2–40.8) |
| 10 | 914.1 | +10.4% | 62.9 (59.6–80.5) | 3.0 (2.2–5.3) |
| 20 | 997.3 | +9.9% | 96.0 (93.0–97.7) | 4.0 (1.9–6.0) |
| 50 | 1322.7 | +1.3% | 49.6 (46.1–62.2) | 54.9 (19.0–56.9) |
| closed | 634.2 | -4.8% | 4.9 (4.7–6.0) | 32.9 (23.7–48.5) |

## Enhanced overhead relative to b5 defaults

| Phase | Commit (MiB) | Change vs default | CPU (% core) | Default CPU |
|---|---:|---:|---:|---:|
| idle | 589.2 | -12.3% | 86.8 (85.8–101.2) | 39.5 (33.2–40.8) |
| 10 | 893.1 | +7.8% | 98.7 (92.8–105.7) | 3.0 (2.2–5.3) |
| 20 | 959.8 | +5.8% | 86.1 (72.2–135.4) | 4.0 (1.9–6.0) |
| 50 | 1328.2 | +1.8% | 47.9 (43.3–48.8) | 54.9 (19.0–56.9) |
| closed | 628.8 | -5.6% | 4.6 (4.6–4.6) | 32.9 (23.7–48.5) |

## Default workload tab counts

| Metric | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 |
|---|---:|---:|---:|---:|
| startup · loaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| startup · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| idle · loaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| idle · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| 1 · loaded | 1.0 (1.0–1.0) | 1.0 (1.0–1.0) | 1.0 (1.0–1.0) | 1.0 (1.0–1.0) |
| 1 · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| 5 · loaded | 5.0 (5.0–5.0) | 5.0 (5.0–5.0) | 5.0 (5.0–5.0) | 5.0 (5.0–5.0) |
| 5 · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| 10 · loaded | 10.0 (10.0–10.0) | 10.0 (10.0–10.0) | 10.0 (10.0–10.0) | 10.0 (10.0–10.0) |
| 10 · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| 20 · loaded | 20.0 (20.0–20.0) | 20.0 (20.0–20.0) | 20.0 (20.0–20.0) | 20.0 (20.0–20.0) |
| 20 · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| 50 · loaded | 50.0 (50.0–50.0) | 50.0 (50.0–50.0) | 50.0 (50.0–50.0) | 50.0 (50.0–50.0) |
| 50 · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| closed · loaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |
| closed · unloaded | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) |

## Gecko reports at 50 tabs (MiB, overlapping categories)

| Metric | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 |
|---|---:|---:|---:|---:|
| explicit | 545.3 (543.9–550.0) | 658.7 (634.3–662.1) | 677.5 (635.6–742.3) | 749.0 (706.5–755.6) |
| heap-allocated | 473.5 (472.6–484.2) | 590.0 (568.7–590.0) | 582.6 (577.9–651.2) | 624.7 (605.3–636.0) |
| window-objects | 77.3 (76.3–77.3) | 73.7 (73.6–73.7) | 73.6 (73.6–76.3) | 73.9 (73.6–75.5) |
| js-non-window | 154.9 (127.9–159.3) | 141.6 (117.1–144.8) | 124.3 (112.2–148.0) | 145.1 (144.4–147.8) |
| gfx | 112.6 (112.6–112.6) | 242.6 (242.6–242.6) | 242.6 (242.6–242.6) | 242.6 (242.6–242.6) |
| images | 84.4 (84.4–84.5) | 86.0 (86.0–86.0) | 85.9 (85.9–85.9) | 85.9 (85.9–85.9) |
| unclassifiedEstimate | — | — | — | 89.4 (76.6–93.5) |

## Windows, workspaces and undo

| Metric | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 |
|---|---:|---:|---:|---:|
| windows · commit (MiB) | 822.5 (819.6–823.0) | 911.6 (902.4–926.7) | 904.7 (835.4–915.4) | 941.4 (938.7–954.5) |
| spaces · commit (MiB) | — | 580.0 (575.2–584.8) | 582.6 (580.2–584.1) | 558.3 (553.4–629.2) |
| undo · commit (MiB) | 560.9 (549.9–583.2) | 606.6 (589.5–622.7) | 618.3 (602.3–621.8) | 621.3 (620.8–642.5) |
| Undo · ms to SSTabRestored | 30.4 (29.5–31.9) | 34.7 (32.3–47.9) | 41.9 (40.9–45.3) | 98.3 (48.1–102.1) |

## Dashboard and JIT memory reports

| Metric | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 |
|---|---:|---:|---:|---:|
| first (ms) | 5.0 (5.0–7.0) | 6.0 (6.0–7.0) | 7.0 (5.0–10.0) | 5.0 (5.0–5.0) |
| steady (ms) | 3.5 (3.0–4.0) | 2.5 (2.5–3.0) | 4.0 (3.0–4.0) | 3.0 (3.0–3.0) |
| frame (ms) | 12.0 (12.0–13.0) | 14.0 (13.0–14.0) | 11.0 (11.0–13.0) | 12.0 (12.0–12.0) |
| idle · code/baseline (KiB) | 1087.9 (1070.3–1131.9) | 655.5 (641.6–663.3) | 620.7 (616.2–645.6) | 1922.7 (1920.0–1922.9) |
| idle · code/ion (KiB) | 156.2 (111.7–169.7) | 124.8 (110.1–153.6) | 92.3 (91.0–110.1) | 344.4 (336.8–346.4) |
| idle · jit-scripts (KiB) | 891.6 (879.4–945.8) | 583.8 (567.9–2944.9) | 528.5 (518.7–551.5) | 3175.0 (3174.5–3180.2) |
| idle · runtime/jit-lazylink (KiB) | 1027.9 (0.0–1027.9) | 2051.9 (2051.9–3211.6) | 2095.9 (2051.9–2227.7) | 4111.4 (3595.6–5655.2) |
| active · code/baseline (KiB) | 1201.2 (1186.9–1218.1) | 733.3 (667.5–735.0) | 714.2 (711.0–759.5) | 1954.2 (1952.7–1954.5) |
| active · code/ion (KiB) | 150.1 (131.4–153.6) | 134.1 (130.7–140.5) | 112.4 (112.3–130.1) | 357.3 (342.3–359.3) |
| active · jit-scripts (KiB) | 1192.2 (1185.8–1207.7) | 793.7 (568.5–805.0) | 767.0 (752.2–810.2) | 3251.3 (3251.3–3256.6) |
| active · runtime/jit-lazylink (KiB) | 719.4 (719.4–1747.3) | 3539.3 (2511.4–3931.0) | 2815.3 (2771.3–2815.3) | 13790.9 (13275.0–15334.6) |
| navigated · code/baseline (KiB) | 606.3 (152.7–608.3) | 151.6 (151.6–156.1) | 151.6 (150.9–151.8) | 150.9 (150.9–150.9) |
| navigated · code/ion (KiB) | 8.5 (8.5–8.5) | 8.5 (8.5–8.5) | 8.5 (8.5–8.5) | 8.5 (8.5–8.5) |
| navigated · jit-scripts (KiB) | 447.7 (113.0–455.2) | 106.9 (106.9–118.6) | 106.9 (106.1–107.4) | 106.1 (106.1–106.1) |
| navigated · runtime/jit-lazylink (KiB) | 459.6 (459.6–459.6) | 591.4 (459.6–591.4) | 459.6 (459.6–459.6) | 459.6 (459.6–591.4) |

## Process distribution at 50 tabs

Groups use the executable arguments available to the operating system. Other includes unrecognized roles and launchers. Content can include extensions.

| Group · private commit (MiB) | Firefox 162.0.2 | Zen 1.28b | Rei b4 | Rei b5 |
|---|---:|---:|---:|---:|
| browser | 383.7 (379.3–384.6) | 504.5 (483.2–507.6) | 495.6 (492.5–604.5) | 617.9 (559.0–626.3) |
| other | 3.9 (3.7–3.9) | 1.5 (1.5–1.5) | 1.4 (1.4–2.0) | 1.5 (1.5–1.5) |
| rdd | 11.7 (11.6–11.9) | 11.7 (11.5–11.9) | 11.5 (11.4–11.6) | 11.7 (11.5–11.8) |
| tab | 718.0 (717.8–718.3) | 690.0 (685.6–690.3) | 680.3 (617.2–688.1) | 667.6 (666.0–687.4) |
| utility | 8.6 (8.3–8.6) | 8.3 (8.3–8.6) | 8.4 (8.3–8.4) | 8.4 (8.3–8.4) |

## Lifecycle batches

Endpoints before reclamation. A rise is not proof of a leak. Bars show commit across equal batches within a row.

| Operation | Build | Cycles | Initial MiB | End MiB | Peak MiB | Trend |
|---|---|---:|---:|---:|---:|---|
| glance | b4 | 50 | 671.2 | 646.6 | 704.6 | ▅▁█▅▂▃ |
| glance | b5 | 50 | 663.5 | 648.9 | 678.5 | ▅▆█▃▁▂ |
| pins | b4 | 100 | 671.9 | 753.6 | 753.6 | ▄▂▂▂▂▁▁▁▇▆█ |
| pins | b5 | 100 | 651.8 | 644.7 | 719.0 | ▄▄▂▁▂▅███▄▄ |
| private | b4 | 50 | 674.9 | 1037.7 | 1037.7 | ▁▁▃▄▅█ |
| private | b5 | 50 | 666.6 | 841.3 | 841.3 | ▁▃▄▆██ |
| restore | b4 | 50 | 715.0 | 758.3 | 769.1 | ▃▁▅█▅▇ |
| restore | b5 | 50 | 667.3 | 698.5 | 798.9 | ▂▂▁▇█▃ |
| settings | b4 | 50 | 678.1 | 754.4 | 802.7 | ▂▁▂▃█▆ |
| settings | b5 | 50 | 664.6 | 756.1 | 799.5 | ▃▂▁▃█▆ |
| splits | b4 | 100 | 676.8 | 709.0 | 752.6 | ▃▂▁▁▃█▅▅▅▅▅ |
| splits | b5 | 100 | 678.8 | 738.0 | 738.0 | ▅▁▁▁▄▄▅▄▅▅█ |
| switches | b4 | 200 | 666.5 | 584.4 | 666.5 | █▃▁▂▁▆▆▄▄▄▄▄▄▃▄▄▄▄▄▄▄ |
| switches | b5 | 200 | 679.0 | 589.4 | 679.0 | █▃▁▂▂▅▆▄▄▄▄▄▄▃▄▄▄▄▄▄▄ |
| tabs | b4 | 100 | 665.9 | 720.8 | 747.9 | ▄▃▄▃▂▁▁▃█▅▇ |
| tabs | b5 | 100 | 611.6 | 633.1 | 676.1 | ▃▄▄▁█▃▆▇▅▅▅ |
| themes | b4 | 100 | 675.6 | 658.3 | 688.7 | ▇▆▃▂▁▁▃▂█▅▆ |
| themes | b5 | 100 | 661.6 | 655.7 | 677.2 | ▇▅▃▁▁▁▁▁█▆▇ |
| windows | b4 | 50 | 669.1 | 1735.5 | 1735.5 | ▁▃▄▆▇█ |
| windows | b5 | 50 | 663.4 | 1222.0 | 1222.0 | ▁▁▃▅▆█ |
| workspaces | b4 | 50 | 674.5 | 548.4 | 674.5 | █▄▃▁▁▁ |
| workspaces | b5 | 50 | 674.9 | 567.1 | 674.9 | █▅▃▁▁▂ |

## b5 refinement

This section reports binary MiB, with a negative percentage meaning lower. The tables above are historical. Each synthetic launch uses a fresh temporary profile, one original blank tab and a single local site. Headless outer size was requested at 1280 × 840. The full sweep requests memory reports and session state after the OS sample. The primary sweep does neither. No benchmark forces collection, discards a tab or changes process limits. Some sessions shared the PC with an older minimized endurance run or follow-up jobs. Treat small differences as uncertain.

Builds in the [underlying samples](refinement/sweep.jsonl) use ff, zen, b4, b5, updated and final. Here b5 is the original 6be30080d34751219cb4b4f367552d4ebb599736 Windows package. The updated label is the intermediate weak-target experiment at a3f75b14707b79c9ad399d98040f1c0d6439e346. The final label is a02dbf67b2f3fed69b3be1b945c1f8b50533a736 with explicit unload. Both use the same native executable and isolated updated JS resources. Its SHA alone cannot identify the overlay. First-patch and control runs used counterbalanced order. Final resource tests came later. Only completed normal sweeps enter summary statistics. Incomplete diagnostic runs contribute only verified checkpoints. Release flags of third-party binaries were not independently matched.

### Normal runs

Private commit, median and observed range. Closed is four seconds after closure, recovered is about twelve. Peak is the largest sampled value within a checkpoint, not a continuous high-water mark.

| Private commit (MiB) | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 640.3 (620.9–675.3) | 674.6 (667.4–679.4) | 660.0 (653.6–676.1) | 672.3 (662.5–677.8) | 666.9 (665.3–667.7) | -0.8% |
| 1 | 613.4 (600.1–620.4) | 720.7 (698.5–725.1) | 720.5 (704.4–723.7) | 731.6 (727.4–784.1) | 726.7 (722.4–733.4) | -0.7% |
| 5 | 685.6 (679.5–688.3) | 800.5 (796.1–804.2) | 801.8 (799.1–804.4) | 810.6 (807.9–814.4) | 810.3 (807.5–812.4) | -0.0% |
| 10 | 718.5 (716.7–724.1) | 836.4 (825.5–869.5) | 831.0 (828.1–831.9) | 834.1 (831.2–834.7) | 837.1 (835.5–842.2) | +0.4% |
| 20 | 822.1 (792.9–835.8) | 933.3 (909.3–953.0) | 908.6 (902.9–935.8) | 918.7 (912.0–954.0) | 936.7 (934.9–947.6) | +2.0% |
| 50 | 1123.9 (1106.0–1174.6) | 1225.1 (1200.3–1310.9) | 1264.6 (1232.0–1324.4) | 1224.2 (1208.1–1269.3) | 1293.2 (1236.3–1296.9) | +5.6% |
| closed | 671.5 (594.6–728.1) | 728.5 (648.7–758.7) | 667.4 (642.3–766.1) | 715.9 (661.4–766.2) | 656.6 (643.6–707.3) | -8.3% |
| recovered | 601.3 (566.5–635.9) | 636.2 (618.6–667.2) | 649.0 (642.2–704.2) | 660.2 (640.7–702.1) | 642.4 (641.1–661.1) | -2.7% |

| Private working set (MiB) | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 414.7 (391.8–450.4) | 426.2 (419.3–430.1) | 412.4 (203.1–426.8) | 413.1 (411.3–418.0) | 158.8 (11.3–414.3) | -61.5% |
| 1 | 372.5 (370.4–377.0) | 396.5 (150.9–396.9) | 392.7 (258.9–398.6) | 408.1 (404.6–451.7) | 270.5 (239.5–406.0) | -33.7% |
| 5 | 429.4 (425.8–430.9) | 450.2 (32.1–453.9) | 446.3 (37.3–452.7) | 460.3 (457.3–462.1) | 308.6 (140.6–338.2) | -33.0% |
| 10 | 444.1 (1.4–444.4) | 456.1 (182.1–464.7) | 453.3 (27.8–457.5) | 458.9 (458.0–460.7) | 222.8 (29.6–269.5) | -51.4% |
| 20 | 506.4 (211.7–522.2) | 512.7 (257.6–548.2) | 251.6 (78.3–531.2) | 510.7 (137.0–514.2) | 329.4 (248.7–359.1) | -35.5% |
| 50 | 659.4 (68.1–723.8) | 659.5 (425.2–684.7) | 493.6 (204.1–682.8) | 272.3 (12.2–689.5) | 501.4 (430.4–560.2) | +84.1% |
| closed | 403.3 (283.2–517.2) | 478.4 (302.4–500.8) | 224.7 (211.5–492.2) | 288.6 (224.6–530.6) | 270.2 (223.5–345.6) | -6.4% |
| recovered | 385.6 (221.3–434.1) | 405.1 (278.6–444.4) | 222.1 (209.5–468.9) | 239.0 (214.4–469.8) | 70.8 (0.7–226.6) | -70.4% |

| Sampled peak commit (MiB) | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 697.9 (680.3–712.2) | 713.5 (688.8–729.1) | 703.8 (677.5–710.9) | 698.7 (671.8–713.8) | 673.6 (670.9–694.8) | -3.6% |
| 1 | 679.5 (652.4–705.4) | 796.2 (788.0–801.2) | 787.3 (784.3–788.8) | 803.5 (779.0–807.5) | 782.5 (762.5–800.1) | -2.6% |
| 5 | 707.7 (701.3–721.2) | 831.1 (800.5–833.4) | 827.9 (804.4–834.7) | 842.3 (814.4–849.8) | 817.7 (813.5–837.7) | -2.9% |
| 10 | 739.8 (733.8–743.9) | 854.5 (847.5–887.3) | 851.9 (844.0–853.2) | 860.8 (858.5–863.1) | 860.5 (857.4–863.4) | -0.0% |
| 20 | 835.8 (826.0–836.8) | 949.2 (937.4–1027.4) | 939.9 (937.1–950.4) | 944.7 (941.9–954.0) | 969.8 (957.6–997.7) | +2.7% |
| 50 | 1171.7 (1152.8–1184.3) | 1286.6 (1263.9–1312.3) | 1307.5 (1290.9–1324.4) | 1291.7 (1273.4–1304.9) | 1296.9 (1293.2–1302.3) | +0.4% |
| closed | 671.5 (635.5–728.1) | 734.1 (700.6–758.7) | 710.8 (681.9–766.1) | 715.9 (690.1–766.2) | 696.5 (695.0–707.3) | -2.7% |
| recovered | 671.8 (630.7–728.6) | 739.6 (657.5–758.5) | 694.0 (669.6–766.2) | 721.6 (668.9–765.8) | 694.9 (682.2–708.1) | -3.7% |

| Two animation frames after switching (ms) | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 25.1 (18.7–26.9) | 22.8 (19.8–33.1) | 22.0 (18.0–28.3) | 21.9 (18.5–27.3) | 26.9 (23.9–29.8) | +23.1% |
| 5 | 30.7 (19.4–35.5) | 20.6 (20.0–26.9) | 21.2 (16.7–28.7) | 22.1 (17.4–32.8) | 26.1 (21.1–32.2) | +18.3% |
| 10 | 23.9 (16.9–34.9) | 23.8 (20.3–29.8) | 21.5 (19.3–28.3) | 21.9 (19.3–31.6) | 25.7 (16.9–30.2) | +17.4% |
| 20 | 29.3 (18.2–31.8) | 21.0 (10.7–28.9) | 12.6 (2.6–27.5) | 11.6 (1.3–15.7) | 16.3 (0.7–17.1) | +40.3% |
| 50 | 25.4 (16.8–33.9) | 14.7 (0.9–32.4) | 7.0 (0.9–8.4) | 4.8 (3.4–11.0) | 12.2 (0.6–13.8) | +155.5% |

| Build | 50-tab repetitions | 50-tab commit | Browser | Content | Content processes | Startup to automation (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| Firefox | 5 | 1123.9 (1106.0–1174.6) | 377.8 (371.1–448.6) | 714.4 (702.9–727.1) | 10.0 (10.0–10.0) | 2368.0 (1888.0–4024.0) |
| Zen | 5 | 1225.1 (1200.3–1310.9) | 517.8 (493.0–630.2) | 686.6 (659.8–693.1) | 10.0 (10.0–10.0) | 2722.0 (2186.0–6048.0) |
| Rei b4 | 5 | 1264.6 (1232.0–1324.4) | 619.5 (527.5–635.9) | 667.3 (620.5–685.2) | 10.0 (10.0–10.0) | 3722.0 (2697.0–6315.0) |
| Original b5 | 5 | 1224.2 (1208.1–1269.3) | 519.4 (509.9–616.3) | 680.9 (632.0–685.4) | 10.0 (10.0–10.0) | 3177.0 (2633.0–6005.0) |
| First patch | 5 | 1241.3 (1196.0–1316.6) | 537.3 (493.3–609.9) | 684.4 (681.8–686.5) | 10.0 (10.0–10.0) | 3536.0 (2659.0–5778.0) |
| Updated b5 | 5 | 1293.2 (1236.3–1296.9) | 586.4 (530.9–593.2) | 684.4 (681.1–685.6) | 10.0 (10.0–10.0) | 3856.0 (3258.0–4758.0) |

### Incremental diagnostics

![Commit by loaded tab count](refinement/tabs.svg)

Each recorded numbered document passed its URI, ready title, current window global and pending-state check. No pending tabs count as loaded. Session bytes measure serialized state, not retained heap. Gecko reporters overlap each other and process accounting. Missing counters are unavailable. No GPU process is expected in headless SWGL mode. Each process group in the JSON lines has count, private commit and private working set in bytes.

| Commit (MiB) | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 642.1 | 672.2 | 671.3 | 672.6 | 668.3 | -0.6% |
| 1 | 603.1 | 727.2 | 731.5 | 731.4 | 733.7 | +0.3% |
| 5 | 691.0 | 803.3 | 805.7 | 809.8 | 812.8 | +0.4% |
| 10 | 738.8 | 834.3 | 837.8 | 837.6 | 839.9 | +0.3% |
| 15 | 765.3 | 887.4 | 898.3 | 894.1 | 948.6 | +6.1% |
| 20 | 860.1 | 911.7 | 913.0 | 916.4 | 917.8 | +0.2% |
| 25 | 860.4 | 1051.7 | 1082.1 | 1073.6 | 1071.1 | -0.2% |
| 30 | 923.9 | 1039.9 | 1055.8 | 1037.7 | 1081.9 | +4.3% |
| 35 | 943.1 | 1045.4 | 1107.8 | 1059.1 | 1073.1 | +1.3% |
| 40 | 983.6 | 1068.9 | 1100.0 | 1090.2 | 1091.8 | +0.1% |
| 45 | 1028.7 | 1108.6 | 1130.6 | 1118.0 | 1123.8 | +0.5% |
| 50 | 1093.0 | 1141.5 | 1169.3 | 1152.2 | 1174.8 | +2.0% |
| 75 | 1346.0 | 1397.3 | 1421.6 | 1375.4 | 1436.8 | +4.5% |
| 100 | 1559.2 | 1585.8 | 1599.9 | 1600.9 | 1702.2 | +6.3% |
| closed | 590.9 | 628.4 | 654.9 | 647.9 | 659.2 | +1.7% |
| recovered | 576.0 | 608.6 | 642.8 | 638.9 | 641.1 | +0.3% |

| Marginal MiB/tab since preceding point | Firefox | Zen | Rei b4 | Original b5 | Updated b5 | vs original b5 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | -38.9 | 55.0 | 60.2 | 58.8 | 65.4 | +11.2% |
| 5 | 22.0 | 19.0 | 18.5 | 19.6 | 19.8 | +0.8% |
| 10 | 9.6 | 6.2 | 6.4 | 5.5 | 5.4 | -2.1% |
| 15 | 5.3 | 10.6 | 12.1 | 11.3 | 21.7 | +92.2% |
| 20 | 18.9 | 4.9 | 2.9 | 4.5 | -6.2 | -238.2% |
| 25 | 0.1 | 28.0 | 33.8 | 31.4 | 30.7 | -2.5% |
| 30 | 12.7 | -2.3 | -5.3 | -7.2 | 2.1 | -129.9% |
| 35 | 3.8 | 1.1 | 10.4 | 4.3 | -1.7 | -140.9% |
| 40 | 8.1 | 4.7 | -1.5 | 6.2 | 3.7 | -40.0% |
| 45 | 9.0 | 7.9 | 6.1 | 5.6 | 6.4 | +15.4% |
| 50 | 12.9 | 6.6 | 7.8 | 6.9 | 10.2 | +48.9% |
| 75 | 10.1 | 10.2 | 10.1 | 8.9 | 10.5 | +17.4% |
| 100 | 8.5 | 7.5 | 7.1 | 9.0 | 10.6 | +17.7% |

Negative marginal values reflect concurrent cleanup. An interval delta is not a document allocation measurement.

![Process types](refinement/process.svg)

### Delayed start

45 seconds of quiet time before the first checkpoint, same active documents.

| Build | 50-tab commit | Parent | Content |
| --- | --- | --- | --- |
| Rei b4 | 1234.9 (1215.7–1254.0) | 536.7 (531.3–542.2) | 676.8 (663.1–690.6) |
| Original b5 | 1245.3 (1239.6–1251.0) | 542.0 (536.4–547.6) | 681.9 (681.8–682.0) |
| Updated b5 | 1235.5 (1230.7–1240.4) | 532.6 (530.6–534.5) | 681.6 (678.6–684.5) |

### Visible windows

GPU counters sum adapter-reported shared bytes across the browser process tree. They may include shared surfaces. Never add this figure to process commit.

| Build | Tabs | Private MiB | GPU process MiB | GPU shared MiB | Images MiB | Graphics MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Firefox | 0 | 809 | 236 | 143 | 1 | 4 |
| Firefox | 1 | 727 | 207 | 166 | 1 | 4 |
| Firefox | 5 | 796 | 201 | 168 | 15 | 5 |
| Firefox | 10 | 829 | 200 | 168 | 15 | 6 |
| Firefox | 20 | 936 | 209 | 168 | 29 | 6 |
| Firefox | 50 | 1242 | 208 | 172 | 85 | 7 |
| Firefox | closed | 811 | 211 | 176 | 1 | 4 |
| Firefox | recovered | 728 | 207 | 176 | 1 | 4 |
| Updated b5 | 0 | 815 | 270 | 213 | 2 | 5 |
| Updated b5 | 1 | 882 | 367 | 321 | 3 | 8 |
| Updated b5 | 5 | 949 | 367 | 321 | 17 | 9 |
| Updated b5 | 10 | 987 | 364 | 321 | 17 | 9 |
| Updated b5 | 20 | 1084 | 370 | 330 | 31 | 9 |
| Updated b5 | 50 | 1392 | 377 | 337 | 86 | 10 |
| Updated b5 | closed | 926 | 378 | 245 | 3 | 5 |
| Updated b5 | recovered | 782 | 283 | 245 | 3 | 5 |
| Original b5 | 0 | 828 | 273 | 217 | 2 | 5 |
| Original b5 | 1 | 880 | 373 | 329 | 3 | 8 |
| Original b5 | 5 | 955 | 375 | 335 | 17 | 9 |
| Original b5 | 10 | 1008 | 379 | 338 | 17 | 9 |
| Original b5 | 20 | 1121 | 388 | 347 | 31 | 9 |
| Original b5 | 50 | 1404 | 394 | 354 | 86 | 10 |
| Original b5 | closed | 970 | 391 | 263 | 3 | 5 |
| Original b5 | recovered | 809 | 302 | 263 | 3 | 5 |

### Repeated lifecycle diagnostics

[Cycle rows](refinement/cycles.jsonl) use the same three-second settling time. The driver stopped tracking new windows. Values are private commit / detached reporter MiB. A dash indicates an unreported bucket or an incomplete batch. The retention label isolates the first startup patch on the original binary. These are single trajectories.

![Window lifecycle](refinement/windows.svg)

| Build | Action | 0 | 10 | 25 | 50 | 100 | 200 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original b5 | splits | 671 / 1 | 636 / — | 685 / 1 | 781 / 0 | 1022 / 1 | 837 / — |
| Original b5 | windows | 655 / 1 | 686 / 72 | 956 / 176 | 1277 / 352 | 1838 / 700 | 3213 / 1415 |
| Original b5 | private | 635 / 0 | 729 / 15 | 824 / 15 | 980 / 23 | 1293 / 369 | — |
| retention | windows | 681 / 1 | 693 / 72 | 903 / 22 | 968 / 205 | 1584 / 548 | 2851 / 1244 |
| First patch | splits | 673 / 1 | 643 / — | 628 / — | 673 / — | 822 / — | 746 / — |
| First patch | switches | 673 / 1 | 576 / — | 537 / — | 602 / — | 607 / — | 587 / — |
| First patch | settings | 675 / 1 | 653 / — | 637 / 14 | 821 / 57 | 837 / 39 | 869 / 4 |
| First patch | restore | 674 / 1 | 684 / — | 702 / — | 708 / — | 774 / 1 | 682 / — |
| First patch | private | 699 / 1 | 730 / 71 | 958 / 176 | 1589 / 37 | 1591 / 37 | 2186 / 15 |
| First patch | windows | 668 / 1 | 676 / 74 | 1010 / 22 | 1037 / 199 | 1585 / 548 | — |
| Updated b5 | splits | 697 / 1 | 668 / — | 688 / 0 | 804 / — | 851 / — | 838 / 0 |
| Updated b5 | settings | 712 / 1 | 681 / 4 | 669 / 28 | 772 / 35 | 933 / 35 | 910 / 56 |
| Updated b5 | switches | 717 / 1 | 612 / — | 546 / — | 560 / — | 604 / — | 587 / — |
| Updated b5 | restore | 708 / 1 | 646 / — | 664 / — | 695 / 0 | 708 / — | 702 / 1 |
| Updated b5 | windows | 710 / 1 | 692 / 37 | 863 / 143 | 1172 / 29 | 1323 / 380 | — |
| Updated b5 | private | 666 / 1 | 692 / 37 | 877 / 15 | 1130 / 8 | 1263 / 355 | — |

### Endurance

The older run.py protocol minimizes the test window for 30 minutes. These background values do not represent foreground RAM. Only runs with a completed five-minute recovery are included. Each background endpoint is checked for non-pending tabs by the original harness. [Per-run checkpoints](refinement/endurance.jsonl) include the recovery samples. The plot shows the first completed run per available build.

![Recovery by time](refinement/recovery.svg)

| Build | Runs | 50 tabs | Background peak | After 30 min | Closed | After 5 min |
| --- | --- | --- | --- | --- | --- | --- |
| b4 | 3 | 1239.2 (1219.5–1306.4) | 1155.5 (1127.5–1166.6) | 1008.8 (987.9–1012.8) | 559.8 (539.0–562.7) | 556.9 (538.4–560.6) |
| 162.0.2 | 1 | 1132.5 (1132.5–1132.5) | 1106.2 (1106.2–1106.2) | 925.1 (925.1–925.1) | 540.0 (540.0–540.0) | 539.5 (539.5–539.5) |
| b5 | 3 | 1250.0 (1230.9–1327.5) | 1168.6 (1120.9–1250.5) | 1012.7 (1008.9–1013.0) | 561.9 (561.2–562.4) | 560.8 (560.0–561.4) |
| final | 1 | 1222.8 (1222.8–1222.8) | 1195.9 (1195.9–1195.9) | 1006.2 (1006.2–1006.2) | 558.3 (558.3–558.3) | 556.1 (556.1–556.1) |

### Remote Settings worker

Each [batch](refinement/records.jsonl) uses five timed calls after a warmup. The first two batches test isolated variants. Every call required identical text. Units are milliseconds, including worker messaging. Batches ran under different machine load.

| Batch | Patch | ASCII | Delta | Mixed |
| --- | --- | --- | --- | --- |
| micro | original | 184.1 (174.7–238.9) | 352.6 (262.1–606.3) | 178.8 (126.9–265.4) |
| micro | ascii | 47.8 (35.6–57.1) | 525.9 (409.6–779.9) | 43.0 (27.1–142.4) |
| micro | compact | 216.9 (157.7–346.0) | 327.8 (309.3–380.2) | 241.7 (166.2–288.7) |
| micro | both | 52.1 (46.8–61.7) | 283.3 (258.1–376.5) | 47.3 (43.9–62.4) |
| micro2 | original | 132.4 (127.9–158.7) | 298.9 (203.0–389.0) | 114.2 (106.1–146.8) |
| micro2 | ascii | 25.2 (24.2–27.6) | 321.7 (309.8–336.3) | 25.2 (20.2–81.9) |
| micro2 | compact | 118.5 (106.2–180.3) | 146.8 (139.1–187.1) | 110.9 (60.9–150.3) |
| micro2 | both | 25.2 (22.7–27.2) | 139.1 (131.6–168.8) | 27.6 (25.1–91.6) |

### Dashboard during worker A/B

Five [runs per variant](refinement/dashboard.jsonl). Active and post-navigation are all-process code, five seconds after leaving the page for the latter. The idle/active/post totals sum populated code categories and exclude unused pages.

| Build | First (ms) | Steady (ms) | Frame (ms) | Idle MiB | Active MiB | Navigated MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Original b5 | 5.0 (4.0–6.0) | 3.0 (2.0–3.0) | 13.0 (13.0–13.0) | 2.9 (2.9–3.0) | 2.9 (2.9–2.9) | 0.8 (0.8–0.8) |
| First patch | 5.0 (5.0–6.0) | 3.0 (2.0–3.0) | 13.0 (13.0–13.0) | 2.9 (2.9–2.9) | 2.9 (2.9–2.9) | 0.8 (0.8–0.8) |

### Startup timing and window recovery

These checks use a separate file for late samples. Both builds remain running after the final closure. A missing detached bucket means Gecko did not report that path. No forced GC or memory pressure signal was issued. The first comparison starts closing windows during startup. A second control, when present, waits 15 seconds before its first checkpoint.

| Build | Start delay | 50 cycles | +5 s | +15 s | +30 s | +60 s |
| --- | --- | --- | --- | --- | --- | --- |
| Original b5 | 0 | 1283 / 355 | 1241 / 351 | 1220 / 351 | 1215 / 351 | 1215 / 351 |
| Updated b5 | 0 | 959 / 198 | 858 / absent | 776 / absent | 768 / absent | 767 / absent |
| Original b5 | 15.0 | 929 / 190 | 926 / absent | 744 / absent | 747 / absent | 748 / absent |
| Updated b5 | 15.0 | 1296 / 15 | 877 / absent | 795 / absent | 790 / absent | 790 / absent |

Each cell is private commit / detached MiB. [Raw follow-ups](refinement/recovery.jsonl).

![Window recovery](refinement/natural.svg)

![Delayed window recovery](refinement/contrast.svg)

### Alternating original and final b5

Separate [counterbalanced comparison](refinement/paired.jsonl). Completed sweeps only, median and observed range.

| Point | Original MiB | Final MiB | Change | Original parent | Final parent | Original switch ms | Final switch ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 673.7 (666.7–681.0) | 676.2 (669.0–680.0) | +0.4% | 463.9 (458.4–468.4) | 461.9 (459.9–471.3) | — | — |
| 1 | 736.4 (731.1–786.7) | 746.1 (730.6–792.6) | +1.3% | 510.5 (504.5–560.9) | 522.5 (506.5–568.4) | 20.6 (15.9–30.5) | 28.4 (19.9–29.2) |
| 5 | 811.4 (807.9–816.0) | 813.8 (810.3–824.2) | +0.3% | 504.2 (499.8–507.7) | 505.3 (501.9–516.7) | 23.5 (18.2–29.0) | 30.7 (26.4–32.6) |
| 10 | 837.0 (833.5–843.2) | 836.1 (833.9–845.4) | -0.1% | 482.3 (480.0–487.3) | 481.2 (479.7–491.5) | 23.9 (19.9–29.5) | 23.7 (17.5–29.6) |
| 20 | 942.6 (939.1–954.1) | 942.5 (938.7–958.8) | -0.0% | 513.7 (511.3–524.2) | 511.9 (507.0–528.6) | 20.6 (6.5–26.7) | 22.4 (12.7–30.3) |
| 50 | 1236.3 (1231.2–1252.7) | 1236.3 (1225.1–1238.4) | -0.0% | 529.6 (519.8–545.1) | 529.3 (518.8–532.0) | 3.2 (1.8–13.0) | 14.6 (6.4–16.9) |
| closed | 724.9 (703.4–725.8) | 711.9 (706.3–726.2) | -1.8% | 556.2 (533.7–557.5) | 543.6 (537.9–557.4) | — | — |
| recovered | 661.0 (656.4–682.0) | 647.4 (642.2–670.3) | -2.1% | 492.5 (486.5–513.5) | 478.4 (473.3–501.0) | — | — |

### High tab counts

[Diagnostic attempts](refinement/followup.jsonl), including runs stopped for low headroom. Only observed endpoints are shown. Do not combine partial runs to calculate a change at 100.

| Batch | Build | 50 tabs | 75 tabs | 100 tabs | Recovered |
| --- | --- | --- | --- | --- | --- |
| final | Updated b5 | 1155.4 (1155.4–1155.4) | 1384.3 (1384.3–1384.3) | — | — |
| recheckfull | Updated b5 | 1179.8 (1179.8–1179.8) | 1431.3 (1431.3–1431.3) | — | — |
| matchedfull | Updated b5 | 1174.8 (1174.8–1174.8) | 1436.8 (1436.8–1436.8) | 1702.2 (1702.2–1702.2) | 641.1 (641.1–641.1) |
| paired100 | Updated b5 | 1206.5 (1206.5–1206.5) | 1466.2 (1466.2–1466.2) | 1747.3 (1747.3–1747.3) | 633.9 (633.9–633.9) |
| paired100 | Original b5 | 1188.9 (1188.9–1188.9) | 1428.8 (1428.8–1428.8) | — | — |
| verify100 | Original b5 | 1172.2 (1172.2–1172.2) | 1435.5 (1435.5–1435.5) | 1729.1 (1729.1–1729.1) | 676.2 (676.2–676.2) |
| verify100 | Updated b5 | 1183.8 (1183.8–1183.8) | 1433.5 (1433.5–1433.5) | 1683.8 (1683.8–1683.8) | 645.0 (645.0–645.0) |

## Validation of window recovery

Five fresh pairs, alternating which build runs first. These exclude the earlier exploratory pair. The test exercises 50 successive browser windows beginning during startup, verifies one remaining browser window and one non-pending tab, and samples without forced collection. Each pair uses the same workload and three-second settling interval. The later endpoint is an additional 60 seconds of inactivity. The operation time column sums the 50 measured create/wait/close operations, including the fixed wait, without checkpoint sleeps. [All five pairs](refinement/validation.jsonl) include the observer and session state, individual timings and late measurements.

| Pair | First | Original MiB | Updated MiB | Original +60 s | Updated +60 s | Original operations (s) | Updated operations (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Updated | 1224.9 | 967.5 | 878.3 | 747.7 | 39.8 | 34.1 |
| 2 | Original | 1242.9 | 1240.6 | 847.3 | 859.7 | 29.7 | 38.4 |
| 3 | Updated | 1281.9 | 1174.7 | 888.3 | 861.8 | 27.4 | 39.1 |
| 4 | Original | 1297.1 | 1227.7 | 878.2 | 843.1 | 27.0 | 28.7 |
| 5 | Updated | 1295.7 | 971.7 | 880.9 | 758.5 | 27.4 | 27.5 |
| Median | | 1281.9 | 1174.7 | 878.3 | 843.1 | 27.4 | 34.1 |

All five pairs had lower updated commit at the three-second checkpoint. The ratio of medians fell 8.4%. Median growth over each run's own starting point fell from 551.0 to 499.8 MiB. Four of five pairs had lower absolute commit one minute later. That reduction was 4.0% by ratio of medians. At one minute neither build reported the detached bucket. This is evidence of earlier release, not permanent retention in every control.

The 37% exploratory recovery difference was not typical. Operation times were higher in four pairs and the median total rose by about 6.6 seconds. At 50 tabs the separate alternating test also had a longer two-frame interval, 14.6 versus 3.2 ms. Headless frame scheduling and OS load vary, and the original package predates additional native settings changes. Neither timing is an isolated estimate of the cost of the listener. No general responsiveness improvement is claimed.
