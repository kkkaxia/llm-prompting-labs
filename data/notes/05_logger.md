# The logger

All sensors are connected to a small computer called the logger. It wakes up every 20 seconds, reads the sensors and goes back to sleep. Awake it uses 38 milliamperes, asleep only 0.05.

A row is saved every ten minutes. It holds the time, the median temperature, the mean wind, the strongest gust, the direction, the rain and the pressure. A day therefore has 144 rows.

The clock of the logger always shows winter time, also in summer. Forgetting this is the most common mistake in the reports: the warmest hour then seems to come an hour too early.

Rows are written to a memory card of 8 gigabytes. The card would be enough for many years, but it is changed every spring, since cards wear out. The old card is kept for 24 months.

If the logger hangs, a guard circuit starts it again after 90 seconds. The number of such restarts is saved in the last column. More than 2 restarts in one day should be reported to the technician.
