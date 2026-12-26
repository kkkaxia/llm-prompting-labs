# Cleaning the data

Raw data are never changed. A program reads them and writes a second file with one more column, the flag. The flag is 0 for a good value, 1 for a doubtful one and 2 for a missing one.

A temperature is doubtful if it differs from the previous row by more than 6 degrees. A pressure is doubtful outside the range from 940 to 1060 hectopascals. Wind above 45 metres per second is doubtful as well.

Short gaps, up to 3 rows, are filled with a straight line between the neighbours. Longer gaps stay empty. Rain is never filled, because rain does not fall along a straight line.

A daily mean is counted only if at least 130 of the 144 rows are good. Otherwise the day is left out and shown as a grey bar in the chart.

In the year 2024 the program marked 2.1 percent of the rows. Most of them came from frozen cups. Two students check the marks every month by looking at the charts, since a rule cannot see everything.
