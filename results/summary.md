# Cross-climate patterns in open beehive datasets

## P6 Sensor faults in the raw data
- MSPB: 3,234 of 1,836,914 readings physically implausible (e.g. 3,234 at -50 C, 3,234 with RH > 100 %), in 2 hives.
- UFC: 142 of 10,182 rows with outside temp and RH both exactly 0 (fault stored as zero).

## P7 Free weather archive vs on-site outside sensor (UFC)
- Outside temperature: r = 0.61, mean bias (site - archive) = +1.2, MAE = 2.1
- Outside humidity: r = 0.47, mean bias (site - archive) = +1.9, MAE = 9.6

## P1 Thermal homeostasis (daily range inside / daily range outside)
| Climate / season | hive-days | in-hive mean T | in-hive daily range | outside daily range | damping ratio (median) |
|---|---|---|---|---|---|
| Brazil tropical (Dec-Mar, on-site outside) | 73 | 35.9 C | 0.5 C | 5.4 C | 0.11 |
| Canada summer (May-Sep, reanalysis outside) | 4,840 | 34.7 C | 0.8 C | 8.4 C | 0.10 |
| Canada transition | 1,519 | 17.2 C | 3.5 C | 7.2 C | 0.56 |
| Canada winter (Dec-Mar, reanalysis outside) | 5,970 | 17.8 C | 1.2 C | 7.1 C | 0.16 |

## P3 Humidity regulation (daily RH range inside / outside)
- Brazil tropical (Dec-Mar, on-site outside): in-hive RH range 1.7 %, outside 21.4 %, ratio 0.08
- Canada summer (May-Sep, reanalysis outside): in-hive RH range 1.8 %, outside 40.0 %, ratio 0.05
- Canada transition: in-hive RH range 2.9 %, outside 33.0 %, ratio 0.09
- Canada winter (Dec-Mar, reanalysis outside): in-hive RH range 2.0 %, outside 26.0 %, ratio 0.07

## P2 Regulation curve: slope of in-hive vs outside temperature (hourly)
- Brazil tropical (Dec-Mar, on-site outside): slope = 0.11 (0 = fully regulated, 1 = follows outside)
- Canada summer (May-Sep, reanalysis outside): slope = 0.21 (0 = fully regulated, 1 = follows outside)
- Canada winter (Dec-Mar, reanalysis outside): slope = 0.00 (0 = fully regulated, 1 = follows outside)

## P4 Weight diurnal cycle (UFC, 2 hives)
- UFC-1: lowest at 11 h (-259 g vs midnight), highest at 0 h (+0 g); end of day -112 g
- UFC-2: lowest at 23 h (-39 g vs midnight), highest at 16 h (+240 g); end of day -39 g
- Daily net change: median -49 g, days with |change| > 1 kg: 6 of 81

## P5 Hives of the same apiary move together (MSPB, daily mean in-hive temperature)
- nectar-bh121: 48 sensor units (tags); correlation of each unit with the apiary median: median r = 0.94 (IQR 0.46-0.98); unit-days deviating > 3 C from the apiary median: 1,838 of 6,629
- nectar-bh131: 38 sensor units (tags); correlation of each unit with the apiary median: median r = 0.95 (IQR 0.82-0.99); unit-days deviating > 3 C from the apiary median: 1,418 of 4,727