# His size and target from the cents (24 Dec 2026, his_size.py)

```
MNQ only at $1.90 possible? {'2026-11-23': False, '2026-11-24': False, '2026-11-25': False, '2026-11-30': True, '2026-12-01': False, '2026-12-02': False, '2026-12-16': False}
2026-11-23 3647.78 trades 1 | size, gross $, sum of points a contract: [(45, 3676.0, 40.84), (94, 3697.5, 19.67), (99, 3707.0, 18.72)]
2026-11-24 525.56 trades 2 | size, gross $, sum of points a contract: [(45, 582.0, 6.47), (94, 625.0, 3.32), (99, 644.0, 3.25)]
2026-11-25 290.56 trades 2 | size, gross $, sum of points a contract: [(45, 347.0, 3.86), (94, 390.0, 2.07), (99, 409.0, 2.07)]
2026-11-30 336.3 trades 2 | size, gross $, sum of points a contract: [(4, 351.5, 43.94), (9, 370.5, 20.58), (53, 394.5, 3.72), (58, 413.5, 3.56)]
2026-12-01 217.78 trades 2 | size, gross $, sum of points a contract: [(25, 255.5, 5.11), (74, 298.5, 2.02), (79, 317.5, 2.01)]
2026-12-02 267.78 trades 2 | size, gross $, sum of points a contract: [(25, 305.5, 6.11), (74, 348.5, 2.35), (79, 367.5, 2.33)]
2026-12-16 -3515.18 trades 3 | size, gross $, sum of points a contract: [(23, -3470.0, -75.43), (28, -3441.5, -61.46), (72, -3405.5, -23.65), (77, -3377.0, -21.93)]
fee remainder in cents {'2026-11-23': 22, '2026-11-24': 44, '2026-11-25': 44, '2026-11-30': 20, '2026-12-01': 22, '2026-12-02': 22, '2026-12-16': 18} | 24 and 25 Nov = 2 x 23 Nov: True
sum of points a day at 20-60 MNQ: {'2026-11-23': [40.84], '2026-11-24': [6.47], '2026-11-25': [3.86], '2026-11-30': [3.72, 3.56], '2026-12-01': [5.11], '2026-12-02': [6.11]}

five normal days
  error 0.4 points a day | (0.01, 'mkt', np.float64(3.0), 0.05) [30.    6.5   4.5   3.    5.75  6.  ]
  error 0.43 points a day | (1, 'mkt', np.float64(2.5), 0.1) [28.    6.5   2.75  3.75  4.25  6.  ]
  error 0.53 points a day | (0.02, 'edge', np.float64(3.0), 0) [24.75  5.    4.    3.25  5.75  6.  ]
  error 0.55 points a day | (0.01, 'mkt', np.float64(3.0), 0.1) [28.    6.5   3.    3.25  6.    6.75]
  error 0.59 points a day | (0.1, 'edge', np.float64(4.0), 0) [24.75  6.5   4.25  5.25  5.    7.  ]
  shuffled days fit as well or better: 0.33

with 23 Nov
  error 1.87 points a day | (1.5, 'mkt', np.float64(3.5), 1) [33.    5.25  4.75  4.    5.    7.  ]
  error 1.96 points a day | (1.5, 'mkt', np.float64(2.5), 1) [33.    7.    1.75  4.5   5.    5.75]
  error 2.04 points a day | (1.5, 'mkt', np.float64(3.0), 1) [33.    4.25  4.75  3.75  6.25  6.  ]
  error 2.14 points a day | (0.01, 'mkt', np.float64(3.0), 0.05) [30.    6.5   4.5   3.    5.75  6.  ]
  error 2.2 points a day | (3, 'mkt', np.float64(4.0), 1) [33.    6.    0.75  4.    3.75  6.25]
  shuffled days fit as well or better: 0.05

random cents: one rule fits as well (0.40) in 13.1%; one size on 23+24+25 Nov 0.2%; one size on 1+2 Dec 2.9%; both 0.00%
  rule (0.01, 'mkt', 3.0, 0.05) error 0.4 [30.    6.5   4.5   3.    5.75  6.  ]
  rule (0.01, 'mkt', 4.0, 0.05) error 1.35 [30.   7.   7.   5.   6.5  6.5]
  rule (0.01, 'mkt', 6.0, 0.05) error 5.0 [30.    7.   10.5  10.75  9.75 12.25]
  rule (0.01, 'mkt', 10.0, 0.05) error 14.2 [30.   20.   20.5  17.75 18.75 19.25]
```
