from functools import wraps
from datetime import datetime, timedelta

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_required, current_user

from extensions import db
from models import User, BlogPost, Comment, Category

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)
    return wrapped


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    stats = {
        "total_users": User.query.count(),
        "total_posts": BlogPost.query.filter_by(status="published").count(),
        "total_comments": Comment.query.count(),
        "pending_posts": BlogPost.query.filter_by(status="pending").count(),
        "reported_posts": BlogPost.query.filter_by(is_reported=True).count(),
        "reported_comments": Comment.query.filter_by(is_reported=True).count(),
    }

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_posts = BlogPost.query.order_by(BlogPost.created_at.desc()).limit(5).all()

    return render_template("admin/dashboard.html", stats=stats, recent_users=recent_users, recent_posts=recent_posts)


@admin_bp.route("/users")
@login_required
@admin_required
def users():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("q", "").strip()

    query = User.query
    if search:
        query = query.filter(User.name.ilike(f"%{search}%") | User.email.ilike(f"%{search}%"))

    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template("admin/users.html", pagination=pagination, users=pagination.items, search=search)


@admin_bp.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@login_required
@admin_required
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You can't suspend your own account.", "error")
        return redirect(url_for("admin.users"))

    user.status = "suspended" if user.status == "active" else "active"
    db.session.commit()
    flash(f"{user.name} is now {user.status}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/toggle-role", methods=["POST"])
@login_required
@admin_required
def toggle_user_role(user_id):
    user = User.query.get_or_404(user_id)
    user.role = "admin" if user.role != "admin" else "author"
    db.session.commit()
    flash(f"{user.name} is now {'an admin' if user.role == 'admin' else 'an author'}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/posts")
@login_required
@admin_required
def posts():
    page = request.args.get("page", 1, type=int)
    status_filter = request.args.get("status", "all")

    query = BlogPost.query
    if status_filter != "all":
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(BlogPost.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template("admin/posts.html", pagination=pagination, posts=pagination.items, status_filter=status_filter)


@admin_bp.route("/posts/<int:post_id>/approve", methods=["POST"])
@login_required
@admin_required
def approve_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    post.status = "published"
    post.published_at = datetime.utcnow()
    post.is_reported = False
    db.session.commit()
    flash(f"\"{post.title}\" approved and published.", "success")
    return redirect(url_for("admin.posts"))


@admin_bp.route("/posts/<int:post_id>/reject", methods=["POST"])
@login_required
@admin_required
def reject_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    post.status = "rejected"
    db.session.commit()
    flash(f"\"{post.title}\" rejected.", "info")
    return redirect(url_for("admin.posts"))


@admin_bp.route("/posts/<int:post_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash("Post removed.", "info")
    return redirect(url_for("admin.posts"))


@admin_bp.route("/comments")
@login_required
@admin_required
def comments():
    page = request.args.get("page", 1, type=int)
    show_reported_only = request.args.get("reported") == "1"

    query = Comment.query
    if show_reported_only:
        query = query.filter_by(is_reported=True)

    pagination = query.order_by(Comment.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template(
        "admin/comments.html",
        pagination=pagination,
        comments=pagination.items,
        show_reported_only=show_reported_only,
    )


@admin_bp.route("/comments/<int:comment_id>/hide", methods=["POST"])
@login_required
@admin_required
def hide_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    comment.is_hidden = not comment.is_hidden
    comment.is_reported = False
    db.session.commit()
    flash("Comment moderation updated.", "success")
    return redirect(url_for("admin.comments"))


@admin_bp.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_comment_admin(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted.", "info")
    return redirect(url_for("admin.comments"))


@admin_bp.route("/api/analytics/posts-per-category")
@login_required
@admin_required
def analytics_posts_per_category():
    rows = (
        db.session.query(Category.name, db.func.count(BlogPost.id))
        .outerjoin(BlogPost, (BlogPost.category_id == Category.id) & (BlogPost.status == "published"))
        .group_by(Category.id)
        .all()
    )
    return jsonify({"labels": [r[0] for r in rows], "values": [r[1] for r in rows]})


@admin_bp.route("/api/analytics/user-growth")
@login_required
@admin_required
def analytics_user_growth():
    """Number of new users registered per month, last 6 months."""
    today = datetime.utcnow()
    labels, values = [], []
    for i in range(5, -1, -1):
        month_start = (today.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
        count = User.query.filter(User.created_at >= month_start, User.created_at < next_month).count()
        labels.append(month_start.strftime("%b"))
        values.append(count)
    return jsonify({"labels": labels, "values": values})


@admin_bp.route("/api/analytics/engagement")
@login_required
@admin_required
def analytics_engagement():
    total_likes = db.session.query(db.func.coalesce(db.func.sum(BlogPost.likes_count), 0)).scalar() or 0
    total_comments = db.session.query(db.func.coalesce(db.func.sum(BlogPost.comments_count), 0)).scalar() or 0
    total_views = db.session.query(db.func.coalesce(db.func.sum(BlogPost.views_count), 0)).scalar() or 0
    return jsonify({
        "labels": ["Views", "Likes", "Comments"],
        "values": [int(total_views), int(total_likes), int(total_comments)],
    })
