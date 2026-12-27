# Live Windows comparison

6 of 6 complete runs met all page, scroll and tab checks. 48 of 48 requests returned HTTP 200.
Each cell shows the median and range. Negative change means a smaller value. Times include browser automation overhead. The comparisons use complete runs.

## Eight public pages

| Metric | b4 | b5 | b5 change |
|---|---:|---:|---:|
| Startup to automation (ms) | 2,542.0 (2,346.0–3,409.0) | 2,510.0 (2,337.0–2,513.0) | -1.3% |
| Total navigation time (ms) | 9,772.0 (8,088.0–10,354.0) | 9,403.0 (8,394.0–10,357.0) | -3.8% |
| First contentful paint (ms) | 498.0 (480.5–504.5) | 478.0 (468.0–485.5) | -4.0% |
| Switch through two frames (ms) | 49.9 (49.8–50.2) | 50.0 (49.6–50.1) | +0.2% |
| Scroll frame interval (ms) | 17.0 (17.0–17.0) | 17.0 (17.0–17.0) | +0.0% |
| Median of worst scroll intervals (ms) | 19.0 (18.0–20.5) | 18.0 (18.0–19.0) | -5.3% |
| Process CPU seconds during loading and scrolling | 29.9 (26.1–36.9) | 30.4 (26.3–35.0) | +1.7% |
| Settled CPU (% of one core) | 20.3 (14.1–34.8) | 24.1 (16.6–42.5) | +18.5% |
| Commit after loads (MiB) | 1,825.9 (1,821.6–1,844.9) | 1,861.8 (1,800.5–1,897.0) | +2.0% |
| Settled commit (MiB) | 1,741.5 (1,668.9–1,761.7) | 1,724.7 (1,710.8–1,728.3) | -1.0% |
| Settled private working set (MiB) | 879.4 (836.1–884.4) | 896.1 (234.6–1,002.1) | +1.9% |
| Commit 10 s after closing (MiB) | 919.4 (859.7–924.5) | 926.4 (914.1–926.9) | +0.8% |

## Navigation by site (ms)

| Metric | b4 | b5 | b5 change |
|---|---:|---:|---:|
| Wikipedia | 929.0 (872.0–1,453.0) | 867.0 (778.0–1,076.0) | -6.7% |
| GitHub | 1,184.0 (1,055.0–1,247.0) | 1,288.0 (1,202.0–1,298.0) | +8.8% |
| MDN | 518.0 (490.0–583.0) | 622.0 (534.0–666.0) | +20.1% |
| Python | 416.0 (408.0–450.0) | 454.0 (419.0–480.0) | +9.1% |
| NASA | 2,882.0 (2,515.0–2,890.0) | 2,664.0 (2,408.0–3,133.0) | -7.6% |
| Hacker News | 1,129.0 (1,113.0–1,522.0) | 1,095.0 (1,054.0–1,109.0) | -3.0% |
| Mozilla | 591.0 (583.0–598.0) | 521.0 (520.0–530.0) | -11.8% |
| BBC News | 1,029.0 (943.0–2,814.0) | 1,986.0 (1,184.0–2,266.0) | +93.0% |

13 of 16 video runs passed. Observed dimensions are listed in the raw data. Automatic quality may vary.

## YouTube · SpaceX splashdown

| Metric | b4 | b5 | b5 change |
|---|---:|---:|---:|
| First observed playback (ms) | 7,331.0 (6,600.0–8,526.0) | 8,304.0 (7,103.0–9,496.0) | +13.3% |
| Video time advanced (s) | 30.0 (30.0–30.0) | 30.0 (30.0–30.0) | +0.0% |
| Total video frames | 1,244.0 (1,242.0–1,247.0) | 1,257.0 (1,218.0–1,272.0) | +1.0% |
| Dropped frames | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | — |
| Waiting events | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | — |
| Median commit (MiB) | 1,660.4 (1,611.3–1,666.5) | 1,626.2 (1,599.1–1,641.8) | -2.1% |
| Peak sampled commit (MiB) | 1,839.6 (1,822.0–1,854.0) | 1,822.9 (1,790.4–1,885.2) | -0.9% |
| Process CPU (% of one core) | 107.5 (106.5–109.0) | 88.2 (53.2–109.0) | -17.9% |

b4 passed 3/4. b5 passed 4/4. Only completed playback intervals enter the timing table.

Unsuccessful attempt on b4, trial 1. Last observed frame count 0 after 55.2 seconds.

## YouTube · Apollo 11

| Metric | b4 | b5 | b5 change |
|---|---:|---:|---:|
| First observed playback (ms) | 6,497.0 (6,376.0–7,037.0) | 6,137.0 (6,119.0–7,631.0) | -5.5% |
| Video time advanced (s) | 30.0 (30.0–30.0) | 30.0 (30.0–30.0) | +0.0% |
| Total video frames | 716.0 (715.0–720.0) | 717.0 (714.0–718.0) | +0.1% |
| Dropped frames | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | — |
| Waiting events | 0.0 (0.0–0.0) | 0.0 (0.0–0.0) | — |
| Median commit (MiB) | 1,648.8 (1,594.2–1,658.6) | 1,622.2 (1,599.6–1,671.1) | -1.6% |
| Peak sampled commit (MiB) | 1,784.8 (1,766.0–1,833.6) | 1,789.3 (1,782.5–1,805.9) | +0.3% |
| Process CPU (% of one core) | 75.5 (60.6–81.1) | 61.2 (58.7–67.5) | -18.9% |

b4 passed 3/4. b5 passed 3/4. Only completed playback intervals enter the timing table.

Unsuccessful attempt on b4, trial 2. Video advanced 0.56 s in 30.1 s. Paused at final sample: True.

Unsuccessful attempt on b5, trial 4. Video advanced 0.20 s in 30.1 s. Paused at final sample: True.

## Interpretation

These are live public pages in visible 1280 × 840 windows on one PC. Each launch used a fresh temporary profile. The site order reverses on alternate trials, as does browser order. Timing includes network and server delays. The pages and media quality can change between requests. A scroll interval includes the display refresh wait. Process CPU totals can miss exited children. The settled CPU interval is approximately ten seconds. One fully occupied logical CPU corresponds to 100%.

Video runs use [NASA's splashdown video](https://www.youtube.com/watch?v=PLc3_vxTNmM) and [Apollo 11 launch footage](https://www.youtube.com/watch?v=XSLRMdYSA9M) with Wikipedia, GitHub, MDN and Python documentation in other tabs. The playback timer includes page navigation and polling. The first 30 seconds after playback starts are sampled every two seconds. A waiting event is a browser signal and may not indicate a visible stall.
