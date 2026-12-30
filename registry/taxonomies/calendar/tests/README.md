# Proposed calendar test vectors
Not yet executable; no live provider validation.

Google: primary alias equals resolved calendar ID; same event ID in distinct calendars differs; rescheduled recurring occurrence retains identity where authoritative metadata permits.
Microsoft: regular and immutable event IDs converge after translation; event moved within mailbox retains immutable identity; shared calendar representations converge only after owner resolution; archive/mailbox changes are not assumed stable.
Both: case-sensitive opaque attributes preserved; unresolved required attributes fail; logical meeting identity is distinct from physical copies.

References: https://developers.google.com/workspace/calendar/api/v3/reference/events ; https://learn.microsoft.com/en-us/graph/outlook-immutable-id ; https://www.rfc-editor.org/rfc/rfc5545
