const eventsDb = db.getSiblingDB('food_surplus_events');

eventsDb.createCollection('raw_events');
eventsDb.raw_events.createIndex({ event_id: 1 }, { unique: true });
eventsDb.raw_events.createIndex({ event_type: 1, occurred_at: -1 });
eventsDb.raw_events.createIndex({ processing_status: 1, received_at: -1 });

eventsDb.createCollection('processing_logs');
eventsDb.processing_logs.createIndex({ event_id: 1, created_at: -1 });
eventsDb.processing_logs.createIndex({ level: 1, created_at: -1 });

eventsDb.createCollection('match_explanations');
eventsDb.match_explanations.createIndex({ listing_id: 1, created_at: -1 });
eventsDb.match_explanations.createIndex({ request_id: 1, created_at: -1 });
