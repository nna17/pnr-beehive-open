# Hive Node V1 schedule budget at Djelfa (34.67 N, 3.26 E, UTC+1)

## Summer solstice: sunrise 5:33, sunset 20:02
| | temp/RH | backup T | weight | motion | battery | uplinks |
|---|---|---|---|---|---|---|
| Activity-aware V1 | 134 | 67 | 176 | 89 | 20 | 47 |
| Fixed 5 min, upload 15 min | 288 | 288 | 288 | 288 | 288 | 96 |
| Fixed 2 min (ramp rate all day), upload 15 min | 720 | 720 | 720 | 720 | 720 | 96 |
Weight readings in the morning + evening ramps: activity-aware 120, fixed 5 min 48

## Winter solstice: sunrise 7:49, sunset 17:39
| | temp/RH | backup T | weight | motion | battery | uplinks |
|---|---|---|---|---|---|---|
| Activity-aware V1 | 115 | 58 | 162 | 80 | 17 | 43 |
| Fixed 5 min, upload 15 min | 288 | 288 | 288 | 288 | 288 | 96 |
| Fixed 2 min (ramp rate all day), upload 15 min | 720 | 720 | 720 | 720 | 720 | 96 |
Weight readings in the morning + evening ramps: activity-aware 120, fixed 5 min 48

## LoRa airtime per uplink (EU868, BW125, CR4/5)
| SF | 27-byte telemetry (ms) | 36-byte telemetry (ms) | 22-byte alert (ms) |
|---|---|---|---|
| 7 | 82 | 98 | 77 |
| 8 | 154 | 175 | 144 |
| 9 | 288 | 329 | 247 |
| 10 | 535 | 575 | 494 |
| 11 | 1069 | 1233 | 987 |
| 12 | 1974 | 2302 | 1810 |

## Daily airtime and duty cycle (36-byte telemetry, summer solstice)
| SF | activity-aware: s/day | duty cycle | fixed 15-min upload: s/day | duty cycle |
|---|---|---|---|---|
| 7 | 4.6 | 0.005 % | 9.4 | 0.011 % |
| 9 | 15.6 | 0.018 % | 31.6 | 0.037 % |
| 10 | 27.3 | 0.032 % | 55.2 | 0.064 % |
| 12 | 109.3 | 0.127 % | 221.0 | 0.256 % |

## Probability that a telemetry frame overlaps another (15-min slot, 36-byte frame)
| hives per gateway | SF | synchronised | spread, 1 channel | spread, 8 channels |
|---|---|---|---|---|
| 10 | 7 | 100 % | 0.2 % | 0.02 % |
| 10 | 9 | 100 % | 0.7 % | 0.08 % |
| 10 | 12 | 100 % | 4.5 % | 0.57 % |
| 50 | 7 | 100 % | 1.1 % | 0.13 % |
| 50 | 9 | 100 % | 3.5 % | 0.45 % |
| 50 | 12 | 100 % | 22.2 % | 3.09 % |
| 100 | 7 | 100 % | 2.1 % | 0.27 % |
| 100 | 9 | 100 % | 7.0 % | 0.90 % |
| 100 | 12 | 100 % | 39.8 % | 6.14 % |