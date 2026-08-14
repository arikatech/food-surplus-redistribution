USE food_surplus;

CREATE TABLE district (
    district_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    active BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE organisation (
    organisation_id CHAR(36) PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    organisation_type ENUM('DONOR', 'RECIPIENT', 'BOTH') NOT NULL,
    district_id INT NOT NULL,
    contact_email VARCHAR(255) NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_organisation_district
        FOREIGN KEY (district_id) REFERENCES district(district_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_organisation_type (organisation_type),
    INDEX idx_organisation_district (district_id)
) ENGINE=InnoDB;

CREATE TABLE food_category (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    storage_type ENUM('AMBIENT', 'CHILLED', 'FROZEN') NOT NULL,
    parent_category_id INT NULL,
    CONSTRAINT fk_food_category_parent
        FOREIGN KEY (parent_category_id) REFERENCES food_category(category_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE food_listing (
    listing_id CHAR(36) PRIMARY KEY,
    source_event_id CHAR(36) NOT NULL UNIQUE,
    donor_id CHAR(36) NOT NULL,
    category_id INT NOT NULL,
    quantity DECIMAL(10,2) NOT NULL,
    unit ENUM('KG', 'ITEM', 'PORTION') NOT NULL,
    available_from DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    pickup_start DATETIME NULL,
    pickup_end DATETIME NULL,
    status ENUM(
        'AVAILABLE', 'PARTIALLY_RESERVED', 'RESERVED',
        'COLLECTED', 'DELIVERED', 'EXPIRED', 'CANCELLED'
    ) NOT NULL DEFAULT 'AVAILABLE',
    version INT NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_listing_quantity CHECK (quantity > 0),
    CONSTRAINT chk_listing_expiry CHECK (expires_at > available_from),
    CONSTRAINT fk_listing_donor
        FOREIGN KEY (donor_id) REFERENCES organisation(organisation_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_listing_category
        FOREIGN KEY (category_id) REFERENCES food_category(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_listing_status_expiry (status, expires_at),
    INDEX idx_listing_donor (donor_id),
    INDEX idx_listing_category (category_id)
) ENGINE=InnoDB;

CREATE TABLE recipient_request (
    request_id CHAR(36) PRIMARY KEY,
    source_event_id CHAR(36) NOT NULL UNIQUE,
    recipient_id CHAR(36) NOT NULL,
    category_id INT NOT NULL,
    required_quantity DECIMAL(10,2) NOT NULL,
    unit ENUM('KG', 'ITEM', 'PORTION') NOT NULL,
    valid_until DATETIME NOT NULL,
    priority TINYINT NOT NULL DEFAULT 3,
    status ENUM('OPEN', 'PARTIALLY_MATCHED', 'MATCHED', 'FULFILLED', 'EXPIRED', 'CANCELLED')
        NOT NULL DEFAULT 'OPEN',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_request_quantity CHECK (required_quantity > 0),
    CONSTRAINT chk_request_priority CHECK (priority BETWEEN 1 AND 5),
    CONSTRAINT fk_request_recipient
        FOREIGN KEY (recipient_id) REFERENCES organisation(organisation_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_request_category
        FOREIGN KEY (category_id) REFERENCES food_category(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_request_status_validity (status, valid_until),
    INDEX idx_request_recipient (recipient_id),
    INDEX idx_request_category (category_id)
) ENGINE=InnoDB;

CREATE TABLE reservation (
    reservation_id CHAR(36) PRIMARY KEY,
    listing_id CHAR(36) NOT NULL,
    request_id CHAR(36) NOT NULL,
    reserved_quantity DECIMAL(10,2) NOT NULL,
    status ENUM('PROPOSED', 'ACCEPTED', 'CANCELLED', 'EXPIRED', 'COMPLETED')
        NOT NULL DEFAULT 'PROPOSED',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_reserved_quantity CHECK (reserved_quantity > 0),
    CONSTRAINT fk_reservation_listing
        FOREIGN KEY (listing_id) REFERENCES food_listing(listing_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_reservation_request
        FOREIGN KEY (request_id) REFERENCES recipient_request(request_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_reservation_pair (listing_id, request_id),
    INDEX idx_reservation_status (status)
) ENGINE=InnoDB;

CREATE TABLE volunteer (
    volunteer_id CHAR(36) PRIMARY KEY,
    display_name VARCHAR(120) NOT NULL,
    district_id INT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_volunteer_district
        FOREIGN KEY (district_id) REFERENCES district(district_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE vehicle (
    vehicle_id CHAR(36) PRIMARY KEY,
    volunteer_id CHAR(36) NOT NULL,
    vehicle_type ENUM('BICYCLE', 'CAR', 'VAN') NOT NULL,
    capacity_kg DECIMAL(10,2) NOT NULL,
    chilled_capable BOOLEAN NOT NULL DEFAULT FALSE,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chk_vehicle_capacity CHECK (capacity_kg > 0),
    CONSTRAINT fk_vehicle_volunteer
        FOREIGN KEY (volunteer_id) REFERENCES volunteer(volunteer_id)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE delivery (
    delivery_id CHAR(36) PRIMARY KEY,
    reservation_id CHAR(36) NOT NULL UNIQUE,
    volunteer_id CHAR(36) NULL,
    vehicle_id CHAR(36) NULL,
    status ENUM('PLANNED', 'ASSIGNED', 'PICKED_UP', 'DELIVERED', 'FAILED', 'CANCELLED')
        NOT NULL DEFAULT 'PLANNED',
    pickup_at DATETIME NULL,
    delivered_at DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_delivery_reservation
        FOREIGN KEY (reservation_id) REFERENCES reservation(reservation_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_delivery_volunteer
        FOREIGN KEY (volunteer_id) REFERENCES volunteer(volunteer_id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_delivery_vehicle
        FOREIGN KEY (vehicle_id) REFERENCES vehicle(vehicle_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE processed_event (
    event_id CHAR(36) PRIMARY KEY,
    event_type VARCHAR(80) NOT NULL,
    processing_status ENUM('RECEIVED', 'COMPLETED', 'REJECTED', 'FAILED') NOT NULL,
    received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    error_message TEXT NULL,
    INDEX idx_processed_event_status (processing_status),
    INDEX idx_processed_event_type (event_type)
) ENGINE=InnoDB;
