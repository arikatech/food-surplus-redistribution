CREATE CONSTRAINT organisation_id_unique IF NOT EXISTS
FOR (n:Organisation) REQUIRE n.organisation_id IS UNIQUE;

CREATE CONSTRAINT district_id_unique IF NOT EXISTS
FOR (n:District) REQUIRE n.district_id IS UNIQUE;

CREATE CONSTRAINT food_category_id_unique IF NOT EXISTS
FOR (n:FoodCategory) REQUIRE n.category_id IS UNIQUE;

CREATE CONSTRAINT listing_id_unique IF NOT EXISTS
FOR (n:Listing) REQUIRE n.listing_id IS UNIQUE;

CREATE CONSTRAINT request_id_unique IF NOT EXISTS
FOR (n:Request) REQUIRE n.request_id IS UNIQUE;

CREATE CONSTRAINT volunteer_id_unique IF NOT EXISTS
FOR (n:Volunteer) REQUIRE n.volunteer_id IS UNIQUE;

CREATE CONSTRAINT vehicle_id_unique IF NOT EXISTS
FOR (n:Vehicle) REQUIRE n.vehicle_id IS UNIQUE;
