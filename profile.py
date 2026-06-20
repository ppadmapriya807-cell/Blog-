from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from extensions import db
from models import User, BlogPost, Follow, Notification
from utils.helpers import save_uploaded_image

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/author/<username>")
def view(username):
    author = User.query.filter_by(username=username).first_or_404()

    page = request.args.get("page", 1, type=int)
    pagination = (
        BlogPost.query.filter_by(author_id=author.id, status="published")
        .order_by(BlogPost.published_at.desc())
        .paginate(page=page, per_page=6, error_out=False)
    )

    is_following = (
        current_user.is_authenticated
        and Follow.query.filter_by(follower_id=current_user.id, author_id=author.id).first() is not None
    )

    return render_template(
        "profile/view.html",
        author=author,
        pagination=pagination,
        posts=pagination.items,
        is_following=is_following,
    )


@profile_bp.route("/author/<username>/follow", methods=["POST"])
@login_required
def toggle_follow(username):
    author = User.query.filter_by(username=username).first_or_404()
    if author.id == current_user.id:
        flash("You can't follow yourself.", "error")
        return redirect(url_for("profile.view", username=username))

    existing = Follow.query.filter_by(follower_id=current_user.id, author_id=author.id).first()
    if existing:
        db.session.delete(existing)
        flash(f"Unfollowed {author.name}.", "info")
    else:
        db.session.add(Follow(follower_id=current_user.id, author_id=author.id))
        db.session.add(Notification(
            user_id=author.id,
            actor_id=current_user.id,
            type="follow",
            message=f"{current_user.name} started following you.",
        ))
        flash(f"You're now following {author.name}.", "success")

    db.session.commit()
    return redirect(url_for("profile.view", username=username))


@profile_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        current_user.name = request.form.get("name", current_user.name).strip()
        current_user.bio = request.form.get("bio", "").strip()
        current_user.website_url = request.form.get("website_url", "").strip()
        current_user.twitter_url = request.form.get("twitter_url", "").strip()
        current_user.linkedin_url = request.form.get("linkedin_url", "").strip()
        current_user.github_url = request.form.get("github_url", "").strip()

        avatar = request.files.get("avatar")
        if avatar and avatar.filename:
            try:
                current_user.avatar_url = save_uploaded_image(avatar, "avatars")
            except ValueError as e:
                flash(str(e), "error")
                return render_template("profile/settings.html")

        new_password = request.form.get("new_password", "")
        if new_password:
            if len(new_password) < 8:
                flash("New password must be at least 8 characters.", "error")
                return render_template("profile/settings.html")
            current_user.set_password(new_password)

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile.settings"))

    return render_template("profile/settings.html")
