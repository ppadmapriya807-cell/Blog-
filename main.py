from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import current_user, login_required
from sqlalchemy import or_

from extensions import db
from models import BlogPost, User, Category, Tag, NewsletterSubscriber, Bookmark, ReadingHistory, Notification

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    featured_posts = (
        BlogPost.query.filter_by(status="published")
        .order_by(BlogPost.views_count.desc())
        .limit(5)
        .all()
    )

    trending_posts = (
        BlogPost.query.filter_by(status="published")
        .order_by((BlogPost.likes_count + BlogPost.comments_count).desc())
        .limit(4)
        .all()
    )

    recent_posts = (
        BlogPost.query.filter_by(status="published")
        .order_by(BlogPost.published_at.desc())
        .limit(6)
        .all()
    )

    categories = Category.query.all()

    popular_authors = (
        User.query.filter(User.role.in_(["author", "admin"]))
        .join(BlogPost, BlogPost.author_id == User.id)
        .filter(BlogPost.status == "published")
        .group_by(User.id)
        .order_by(db.func.count(BlogPost.id).desc())
        .limit(4)
        .all()
    )

    return render_template(
        "home.html",
        featured_posts=featured_posts,
        trending_posts=trending_posts,
        recent_posts=recent_posts,
        categories=categories,
        popular_authors=popular_authors,
    )


@main_bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    results = []

    if query:
        results = (
            BlogPost.query.filter(BlogPost.status == "published")
            .filter(
                or_(
                    BlogPost.title.ilike(f"%{query}%"),
                    BlogPost.excerpt.ilike(f"%{query}%"),
                )
            )
            .order_by(BlogPost.published_at.desc())
            .limit(30)
            .all()
        )

    return render_template("blog/search_results.html", query=query, results=results)


@main_bp.route("/api/search-suggestions")
def search_suggestions():
    """Lightweight JSON endpoint for the navbar autosuggest dropdown."""
    query = request.args.get("q", "").strip()
    if len(query) < 2:
        return jsonify({"posts": [], "authors": [], "categories": []})

    posts = (
        BlogPost.query.filter_by(status="published")
        .filter(BlogPost.title.ilike(f"%{query}%"))
        .limit(5)
        .all()
    )
    authors = User.query.filter(User.name.ilike(f"%{query}%")).limit(3).all()
    categories = Category.query.filter(Category.name.ilike(f"%{query}%")).limit(3).all()

    return jsonify({
        "posts": [{"title": p.title, "slug": p.slug, "image": p.featured_image} for p in posts],
        "authors": [{"name": a.name, "username": a.username, "avatar": a.avatar_url} for a in authors],
        "categories": [{"name": c.name, "slug": c.slug} for c in categories],
    })


@main_bp.route("/newsletter/subscribe", methods=["POST"])
def newsletter_subscribe():
    email = request.form.get("email", "").strip().lower()
    if "@" not in email or "." not in email:
        flash("Please enter a valid email address.", "error")
        return redirect(request.referrer or url_for("main.home"))

    existing = NewsletterSubscriber.query.filter_by(email=email).first()
    if not existing:
        db.session.add(NewsletterSubscriber(email=email))
        db.session.commit()

    flash("You're subscribed! Look out for our next edition.", "success")
    return redirect(request.referrer or url_for("main.home"))


@main_bp.route("/bookmarks")
@login_required
def bookmarks():
    saved = (
        Bookmark.query.filter_by(user_id=current_user.id)
        .order_by(Bookmark.created_at.desc())
        .all()
    )
    return render_template("blog/bookmarks.html", bookmarks=saved)


@main_bp.route("/reading-history")
@login_required
def reading_history():
    history = (
        ReadingHistory.query.filter_by(user_id=current_user.id)
        .order_by(ReadingHistory.read_at.desc())
        .limit(50)
        .all()
    )
    return render_template("blog/reading_history.html", history=history)


@main_bp.route("/notifications")
@login_required
def notifications():
    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return render_template("blog/notifications.html", notifications=items)
