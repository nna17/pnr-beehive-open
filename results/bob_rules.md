# Rule evidence from the German BeeObserver hourly data

Hourly rows: 638,412; sensor kits (colonies): 78; period 2019-06-24 to 2022-12-31

## E1. Damping ratio by probe position (same hives, same days)

Median daily damping ratio D = in-hive daily range / outside daily range; centre = t_i_3, margins = t_i_1, t_i_5.

| Season | hive-days | hives | t_i_1 (margin) | t_i_2 | t_i_3 (centre) | t_i_4 | t_i_5 (margin) | margin/centre (paired median) | centre mean T | margin mean T |
|---|---|---|---|---|---|---|---|---|---|---|
| summer (Jun-Aug) | 4,060 | 51 | 0.35 | 0.16 | 0.13 | 0.13 | 0.29 | 1.64 | 33.1 | 29.8 |
| spring/autumn (Mar-May, Sep-Nov) | 6,717 | 56 | 0.58 | 0.43 | 0.37 | 0.40 | 0.52 | 1.23 | 21.4 | 19.0 |
| winter (Dec-Feb) | 1,928 | 40 | 0.69 | 0.64 | 0.64 | 0.59 | 0.64 | 1.08 | 9.8 | 9.3 |

Summer, per hive (51 hives): margin damping exceeds centre damping in 84 % of hives; median within-hive gap margin - centre = 0.136; between-hive inter-quartile range at the centre = 0.258 (gap / IQR = 0.53).

## E2. Weight drop at logged swarming events: raw vs device-side smoothing

Exponential filter per hour alpha = 0.219 (prototype gain 0.06 per 15-min reading).

Logged swarms with a raw hourly drop above 0.5 kg in the 7 days before to 1 day after the log: 16 (of 43 logged), in 12 colonies.

- median largest hourly drop, raw: -3.46 kg (range -1.12 to -14.62)
- median largest hourly drop, smoothed on the device: -0.75 kg
- median share of the drop kept after smoothing: 22 % (inter-quartile 22-28 %)
- events whose smoothed hourly drop still exceeds 0.5 kg: 13 of 16