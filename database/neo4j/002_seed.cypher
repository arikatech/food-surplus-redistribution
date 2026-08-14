MERGE (central:District {district_id: 1}) SET central.name = 'Central';
MERGE (north:District {district_id: 2}) SET north.name = 'North';
MERGE (east:District {district_id: 3}) SET east.name = 'East';
MERGE (south:District {district_id: 4}) SET south.name = 'South';
MERGE (west:District {district_id: 5}) SET west.name = 'West';

MERGE (central)-[:ADJACENT_TO]->(north);
MERGE (north)-[:ADJACENT_TO]->(central);
MERGE (central)-[:ADJACENT_TO]->(east);
MERGE (east)-[:ADJACENT_TO]->(central);
MERGE (central)-[:ADJACENT_TO]->(south);
MERGE (south)-[:ADJACENT_TO]->(central);
MERGE (central)-[:ADJACENT_TO]->(west);
MERGE (west)-[:ADJACENT_TO]->(central);

MERGE (bakery:FoodCategory {category_id: 1}) SET bakery.name = 'Bakery', bakery.storage_type = 'AMBIENT';
MERGE (meals:FoodCategory {category_id: 2}) SET meals.name = 'Prepared Meals', meals.storage_type = 'CHILLED';
MERGE (produce:FoodCategory {category_id: 3}) SET produce.name = 'Fruit and Vegetables', produce.storage_type = 'AMBIENT';
MERGE (dairy:FoodCategory {category_id: 4}) SET dairy.name = 'Dairy', dairy.storage_type = 'CHILLED';
MERGE (frozen:FoodCategory {category_id: 5}) SET frozen.name = 'Frozen Food', frozen.storage_type = 'FROZEN';

MERGE (d1:Organisation {organisation_id: '10000000-0000-0000-0000-000000000001'})
SET d1.name = 'Sunrise Bakery', d1.type = 'DONOR';
MERGE (d1)-[:LOCATED_IN]->(central);
MERGE (d1)-[:CAN_SUPPLY]->(bakery);

MERGE (d2:Organisation {organisation_id: '10000000-0000-0000-0000-000000000002'})
SET d2.name = 'Campus Canteen', d2.type = 'DONOR';
MERGE (d2)-[:LOCATED_IN]->(east);
MERGE (d2)-[:CAN_SUPPLY]->(meals);

MERGE (r1:Organisation {organisation_id: '20000000-0000-0000-0000-000000000001'})
SET r1.name = 'Community Kitchen', r1.type = 'RECIPIENT';
MERGE (r1)-[:LOCATED_IN]->(north);
MERGE (r1)-[:NEEDS]->(bakery);
MERGE (r1)-[:NEEDS]->(produce);

MERGE (r2:Organisation {organisation_id: '20000000-0000-0000-0000-000000000002'})
SET r2.name = 'Student Support Centre', r2.type = 'RECIPIENT';
MERGE (r2)-[:LOCATED_IN]->(east);
MERGE (r2)-[:NEEDS]->(meals);
MERGE (r2)-[:NEEDS]->(dairy);
