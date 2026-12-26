# Sending data by radio

The station has no cable for data. It sends them by radio to a receiver in the lecture hall. The radio works at 868 megahertz and sends with a power of 14 milliwatts, so the battery is not used up quickly.

One message has 22 bytes. It is sent every ten minutes and answered by the receiver. Without an answer the station tries again, 4 times at most, and then waits for the next turn. The message is not lost, because the row stays on the memory card.

Every message has a number that grows by one. A gap in the numbers shows that something is missing. After 65535 the number starts again from zero, and a program must not treat this as a gap.

In a normal week 1.3 percent of the messages do not arrive. During storms it was as much as 17 percent. The aerial points to the south-east, straight at the lecture hall.

The messages are not encrypted. They hold nothing secret, but they carry a signature of 4 bytes, so that nobody can send false data.
