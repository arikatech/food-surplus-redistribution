# MQTT Event Contracts — Version 1.0

All messages are UTF-8 JSON. Every event has a globally unique `event_id`, an ISO-8601 `occurred_at`, a `producer_id`, and `schema_version = "1.0"`.

## Topics

| Topic | Event type | Publisher |
|---|---|---|
| `food/listings/new` | `surplus.created` | Donor simulator |
| `food/requests/new` | `request.created` | Recipient simulator |
| `food/deliveries/status` | `delivery.status` | Delivery simulator |
| `food/matches/result` | `match.created` | Processor |
| `food/alerts/expiring` | `listing.expiring` | Processor |
| `food/dead-letter` | rejected event | Processor |

## Example: surplus.created

```json
{
  "event_id": "5e573a70-5b43-4ffd-bc79-3dc5a4f37d45",
  "event_type": "surplus.created",
  "occurred_at": "2026-07-14T14:00:00+02:00",
  "producer_id": "10000000-0000-0000-0000-000000000001",
  "schema_version": "1.0",
  "listing_id": "30000000-0000-0000-0000-000000000001",
  "donor_id": "10000000-0000-0000-0000-000000000001",
  "category_id": 1,
  "quantity": 20,
  "unit": "ITEM",
  "storage_type": "AMBIENT",
  "available_from": "2026-07-14T14:00:00+02:00",
  "expires_at": "2026-07-14T19:00:00+02:00",
  "pickup_start": "2026-07-14T15:00:00+02:00",
  "pickup_end": "2026-07-14T18:00:00+02:00",
  "allergens": ["GLUTEN", "MILK"],
  "notes": "Use the side entrance."
}
```

## Idempotency rule

`event_id` is the idempotency key. An event already marked `COMPLETED` must not change the operational state a second time.
