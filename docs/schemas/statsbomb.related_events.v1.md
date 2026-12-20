## statsbomb.related_events v1

One row per entry of an event's related_events list. Some links are listed by only one of the two events.

| Column | Type | Description |
| --- | --- | --- |
| `event_id` | `string` | id of the event that lists the other, as in the events table. |
| `related_event_id` | `string` | id of the event it lists, in the same match. |
| `match_id` (partition) | `int32` | StatsBomb match ID, held in the partition directory name. |
