-- =====================================================================
-- InsightHub — Premium Blog Platform
-- MySQL Database Schema
-- =====================================================================
-- Run this once against an empty database to create the full schema:
--   mysql -u root -p insighthub < schema.sql
--
-- The Flask app can also create these tables automatically via
-- SQLAlchemy (`flask --app app init-db`), but this file is provided
-- for direct DBA setup, migrations review, and documentation.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS insighthub
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE insighthub;

SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    name              VARCHAR(120)  NOT NULL,
    username           VARCHAR(60)  NOT NULL UNIQUE,
    email             VARCHAR(180)  NOT NULL UNIQUE,
    password_hash     VARCHAR(255)  NOT NULL,
    avatar_url        VARCHAR(255)  DEFAULT NULL,
    bio               TEXT          DEFAULT NULL,
    role              ENUM('reader','author','admin') NOT NULL DEFAULT 'author',
    status            ENUM('active','suspended') NOT NULL DEFAULT 'active',
    website_url       VARCHAR(255)  DEFAULT NULL,
    twitter_url       VARCHAR(255)  DEFAULT NULL,
    linkedin_url      VARCHAR(255)  DEFAULT NULL,
    github_url        VARCHAR(255)  DEFAULT NULL,
    reset_token       VARCHAR(180)  DEFAULT NULL,
    reset_token_expiry DATETIME     DEFAULT NULL,
    created_at        DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                                     ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- follows  (author <-> follower, supports "Total followers")
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS follows;
CREATE TABLE follows (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    follower_id   INT NOT NULL,
    author_id     INT NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_follow (follower_id, author_id),
    CONSTRAINT fk_follow_follower FOREIGN KEY (follower_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_follow_author   FOREIGN KEY (author_id)   REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- categories
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS categories;
CREATE TABLE categories (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(80)  NOT NULL UNIQUE,
    slug        VARCHAR(90)  NOT NULL UNIQUE,
    description VARCHAR(255) DEFAULT NULL,
    icon        VARCHAR(40)  DEFAULT NULL,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- tags
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS tags;
CREATE TABLE tags (
    id    INT AUTO_INCREMENT PRIMARY KEY,
    name  VARCHAR(60) NOT NULL UNIQUE,
    slug  VARCHAR(70) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- blog_posts
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS blog_posts;
CREATE TABLE blog_posts (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    author_id       INT NOT NULL,
    category_id     INT DEFAULT NULL,
    title           VARCHAR(220) NOT NULL,
    slug            VARCHAR(240) NOT NULL UNIQUE,
    excerpt         VARCHAR(400) DEFAULT NULL,
    content         LONGTEXT NOT NULL,
    featured_image  VARCHAR(255) DEFAULT NULL,
    status          ENUM('draft','published','pending','rejected') NOT NULL DEFAULT 'draft',
    reading_time    INT DEFAULT 1,
    views_count     INT NOT NULL DEFAULT 0,
    likes_count     INT NOT NULL DEFAULT 0,
    comments_count  INT NOT NULL DEFAULT 0,
    is_reported     BOOLEAN NOT NULL DEFAULT FALSE,
    published_at    DATETIME DEFAULT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                   ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_post_author   FOREIGN KEY (author_id)   REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_post_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    FULLTEXT KEY ft_title_content (title, excerpt)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- post_tags  (many-to-many between blog_posts and tags)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS post_tags;
CREATE TABLE post_tags (
    post_id INT NOT NULL,
    tag_id  INT NOT NULL,
    PRIMARY KEY (post_id, tag_id),
    CONSTRAINT fk_pt_post FOREIGN KEY (post_id) REFERENCES blog_posts(id) ON DELETE CASCADE,
    CONSTRAINT fk_pt_tag  FOREIGN KEY (tag_id)  REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- comments  (nested via parent_id)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS comments;
CREATE TABLE comments (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    post_id     INT NOT NULL,
    user_id     INT NOT NULL,
    parent_id   INT DEFAULT NULL,
    content     TEXT NOT NULL,
    likes_count INT NOT NULL DEFAULT 0,
    is_reported BOOLEAN NOT NULL DEFAULT FALSE,
    is_hidden   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                                   ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_comment_post   FOREIGN KEY (post_id)   REFERENCES blog_posts(id) ON DELETE CASCADE,
    CONSTRAINT fk_comment_user   FOREIGN KEY (user_id)   REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_comment_parent FOREIGN KEY (parent_id) REFERENCES comments(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- likes  (polymorphic: post likes or comment likes)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS likes;
CREATE TABLE likes (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    user_id      INT NOT NULL,
    target_type  ENUM('post','comment') NOT NULL,
    target_id    INT NOT NULL,
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_like (user_id, target_type, target_id),
    CONSTRAINT fk_like_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- views  (one row per page view, supports view counters & analytics)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS views;
CREATE TABLE views (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    post_id     INT NOT NULL,
    user_id     INT DEFAULT NULL,
    ip_address  VARCHAR(64) DEFAULT NULL,
    viewed_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_view_post FOREIGN KEY (post_id) REFERENCES blog_posts(id) ON DELETE CASCADE,
    CONSTRAINT fk_view_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- bookmarks  (saved articles / reading list)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS bookmarks;
CREATE TABLE bookmarks (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    post_id    INT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_bookmark (user_id, post_id),
    CONSTRAINT fk_bookmark_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_bookmark_post FOREIGN KEY (post_id) REFERENCES blog_posts(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- notifications
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS notifications;
CREATE TABLE notifications (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    actor_id    INT DEFAULT NULL,
    type        ENUM('comment','reply','like','follow','system') NOT NULL,
    post_id     INT DEFAULT NULL,
    comment_id  INT DEFAULT NULL,
    message     VARCHAR(255) NOT NULL,
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notif_user    FOREIGN KEY (user_id)    REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_notif_actor   FOREIGN KEY (actor_id)   REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_notif_post    FOREIGN KEY (post_id)    REFERENCES blog_posts(id) ON DELETE CASCADE,
    CONSTRAINT fk_notif_comment FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- newsletter_subscribers
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS newsletter_subscribers;
CREATE TABLE newsletter_subscribers (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    email      VARCHAR(180) NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- reading_history
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS reading_history;
CREATE TABLE reading_history (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    post_id    INT NOT NULL,
    read_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_history_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_history_post FOREIGN KEY (post_id) REFERENCES blog_posts(id) ON DELETE CASCADE
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- Helpful indexes for common queries (listing, filtering, sorting)
-- ---------------------------------------------------------------------
CREATE INDEX idx_posts_status_published   ON blog_posts (status, published_at);
CREATE INDEX idx_posts_author             ON blog_posts (author_id);
CREATE INDEX idx_posts_category           ON blog_posts (category_id);
CREATE INDEX idx_comments_post            ON comments (post_id);
CREATE INDEX idx_views_post               ON views (post_id);
CREATE INDEX idx_notifications_user_read  ON notifications (user_id, is_read);

-- ---------------------------------------------------------------------
-- Seed: default categories (safe to re-run)
-- ---------------------------------------------------------------------
INSERT INTO categories (name, slug, description, icon) VALUES
  ('Technology',    'technology',    'Software, AI, and the tools shaping tomorrow.', 'cpu'),
  ('Lifestyle',     'lifestyle',     'Living well, intentionally and beautifully.',   'sun'),
  ('Business',      'business',      'Strategy, leadership, and the world of work.',  'briefcase'),
  ('Travel',        'travel',        'Stories and guides from around the globe.',     'compass'),
  ('Design',        'design',        'Craft, aesthetics, and the creative process.',  'feather'),
  ('Health',        'health',        'Wellness, fitness, and the science of feeling good.', 'heart'),
  ('Culture',       'culture',       'Art, ideas, and the world we share.',           'book')
ON DUPLICATE KEY UPDATE name = name;
