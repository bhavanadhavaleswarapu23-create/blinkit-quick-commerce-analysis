-- =====================================================================
-- MASAI Capstone Project-1: Blinkit Quick-Commerce Delivery Bottleneck
-- Part A - Database foundation (schema.sql)
-- Requires MySQL 8.0 or later. Run on an empty server.
-- =====================================================================

CREATE DATABASE blinkit_ops;
USE blinkit_ops;

-- ---------------------------------------------------------------------
-- 1. clusters: neighbourhood groups of dark stores (each in one city)
-- ---------------------------------------------------------------------
CREATE TABLE clusters (
    cluster_id   INT         NOT NULL AUTO_INCREMENT,
    cluster_name VARCHAR(40) NOT NULL,
    city         VARCHAR(20) NOT NULL,
    PRIMARY KEY (cluster_id)
);

-- ---------------------------------------------------------------------
-- 2. dark_stores: small fulfilment warehouses, each in one cluster
--    cluster_id allows NULL (needed for ON DELETE SET NULL)
-- ---------------------------------------------------------------------
CREATE TABLE dark_stores (
    store_id         INT         NOT NULL AUTO_INCREMENT,
    store_name       VARCHAR(40) NOT NULL,
    cluster_id       INT         NULL,
    pickers_on_shift INT         NOT NULL,
    PRIMARY KEY (store_id),
    FOREIGN KEY (cluster_id) REFERENCES clusters (cluster_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

-- ---------------------------------------------------------------------
-- 3. categories: product categories
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    category_id   INT         NOT NULL AUTO_INCREMENT,
    category_name VARCHAR(40) NOT NULL,
    PRIMARY KEY (category_id)
);

-- ---------------------------------------------------------------------
-- 4. orders: one row per order (placed at one store, one category)
--    store_id and category_id allow NULL (needed for ON DELETE SET NULL)
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    order_id         INT         NOT NULL AUTO_INCREMENT,
    store_id         INT         NULL,
    category_id      INT         NULL,
    order_week       INT         NOT NULL,
    order_hour       INT         NOT NULL,
    day_part         VARCHAR(12) NOT NULL,
    pick_minutes     INT         NOT NULL,
    ride_minutes     INT         NOT NULL,
    delivery_minutes INT         NOT NULL,
    within_10_min    INT         NOT NULL,
    order_value_inr  INT         NOT NULL,
    PRIMARY KEY (order_id),
    FOREIGN KEY (store_id) REFERENCES dark_stores (store_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    FOREIGN KEY (category_id) REFERENCES categories (category_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);