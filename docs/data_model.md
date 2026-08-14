# Phase 1 Data Model

## Database responsibilities

- **MariaDB:** authoritative organisations, listings, requests, reservations and deliveries.
- **MongoDB:** complete raw events, validation failures, processing logs and match explanations.
- **Neo4j:** donor/recipient/category/district/volunteer relationships used for candidate discovery.

## MariaDB relationship summary

```text
District 1---* Organisation
Organisation(DONOR) 1---* FoodListing *---1 FoodCategory
Organisation(RECIPIENT) 1---* RecipientRequest *---1 FoodCategory
FoodListing 1---* Reservation *---1 RecipientRequest
Reservation 1---0..1 Delivery
Volunteer 1---* Vehicle
Volunteer/Vehicle 0..1---* Delivery
```

## Neo4j graph summary

```text
(Organisation)-[:LOCATED_IN]->(District)
(Organisation)-[:CAN_SUPPLY]->(FoodCategory)
(Organisation)-[:NEEDS]->(FoodCategory)
(District)-[:ADJACENT_TO]->(District)
(Listing)-[:OFFERS]->(FoodCategory)
(Request)-[:REQUESTS]->(FoodCategory)
(Volunteer)-[:AVAILABLE_IN]->(District)
(Vehicle)-[:SUITABLE_FOR]->(FoodCategory)
```

MariaDB commits reservations. Neo4j only proposes candidates; it is not the authority for remaining quantity.
