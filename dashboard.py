from flask import Blueprint, render_template, request
from flask_login import login_required, current_user

from extensions import db
from models import BlogPost, Comment, Notification

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    my_posts = BlogPost.query.filter_by(author_id=current_user.id)

    stats = {
        "total_posts": my_posts.filter_by(status="published").count(),
        "total_comments": Comment.query.join(BlogPost).filter(BlogPost.author_id == current_user.id).count(),
        "total_views": current_user.total_views,
        "draft_posts": my_posts.filter_by(status="draft").count(),
    }

    recent_posts = my_posts.order_by(BlogPost.updated_at.desc()).limit(6).all()

    recent_comments = (
        Comment.query.join(BlogPost)
        .filter(BlogPost.author_id == current_user.id)
        .order_by(Comment.created_at.desc())
        .limit(8)
        .all()
    )

    notifications = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )

    return render_template(
        "dashboard/index.html",
        stats=stats,
        recent_posts=recent_posts,
        recent_comments=recent_comments,
        notifications=notifications,
    )


@dashboard_bp.route("/dashboard/posts")
@login_required
def my_posts():
    status_filter = request.args.get("status", "all")
    page = request.args.get("page", 1, type=int)

    query = BlogPost.query.filter_by(author_id=current_user.id)
    if status_filter in ("draft", "published"):
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(BlogPost.updated_at.desc()).paginate(page=page, per_page=10, error_out=False)

    return render_template(
        "dashboard/my_posts.html",
        pagination=pagination,
        posts=pagination.items,
        status_filter=status_filter,
    )
