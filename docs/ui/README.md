# User interface (tasks 1.6 and 1.7)

Screenshots from the local build with the synthetic development data (`db/seed_dev.sql`).

**Booking page (student).** Devices on the left with the student's SOP status for each. On the right: the device's day timeline (opening hours, booked slots, the student's own bookings) and the booking form. Start times that are already taken are disabled in the list.

![Booking page: device list with SOP status, day timeline and booking form](booking-page.jpg)

**SOP gate (student).** For a device whose current SOP the student hasn't acknowledged, the page shows the SOP version and a confirmation checkbox. The booking form stays locked until the acknowledgement is recorded. If the SOP was updated since the student last acknowledged it, the page says so and asks them to confirm the new version.

![SOP gate: booking is locked until the student acknowledges the current SOP version](sop-gate.jpg)

**Lab schedule (technician).** Every device's timeline for one day, with summary tiles and the full bookings list. A technician can cancel any booking but must give a reason, which the student then sees on their bookings page. A week view is also available.

![Technician lab schedule: device timelines for one day, summary tiles and the bookings list](technician-schedule-day.jpg)
