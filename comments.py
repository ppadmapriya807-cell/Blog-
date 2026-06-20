from flask import Blueprint, request, redirect, url_for, flash, jsonify, abort
from flask_login import current_user, login_required

from extensions import db
from models import BlogPost, Comment, Like, Notification

comments_bp = Blueprint("comments", __name__)


@comments_bp.route("/blog/<slug>/comments", methods=["POST"])
@login_required
def add_comment(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    content = request.form.get("content", "").strip()
    parent_id = request.form.get("parent_id") or None

    if not content:
        flash("Comment cannot be empty.", "error")
        return redirect(url_for("blog.single", slug=slug) + "#comments")

    comment = Comment(post_id=post.id, user_id=current_user.id, parent_id=parent_id, content=content)
    db.session.add(comment)
    post.comments_count += 1

    # Notify the post author (and parent comment author, if replying)
    if post.author_id != current_user.id:
        db.session.add(Notification(
            user_id=post.author_id,
            actor_id=current_user.id,
            type="comment",
            post_id=post.id,
            message=f"{current_user.name} commented on your post \"{post.title}\".",
        ))

    if parent_id:
        parent = Comment.query.get(parent_id)
        if parent and parent.user_id != current_user.id:
            db.session.add(Notification(
                user_id=parent.user_id,
                actor_id=current_user.id,
                type="reply",
                post_id=post.id,
                message=f"{current_user.name} replied to your comment.",
            ))

    db.session.commit()
    flash("Comment posted.", "success")
    return redirect(url_for("blog.single", slug=slug) + "#comments")


@comments_bp.route("/comments/<int:comment_id>/edit", methods=["POST"])
@login_required
def edit_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.user_id != current_user.id:
        abort(403)

    content = request.form.get("content", "").strip()
    if not content:
        return jsonify({"error": "Comment cannot be empty."}), 400

    comment.content = content
    db.session.commit()
    return jsonify({"success": True, "content": comment.content})


@comments_bp.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    post = comment.post
    if comment.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    post.comments_count = max(0, post.comments_count - 1)
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted.", "info")
    return redirect(url_for("blog.single", slug=post.slug) + "#comments")


@comments_bp.route("/comments/<int:comment_id>/like", methods=["POST"])
@login_required
def toggle_comment_like(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    existing = Like.query.filter_by(user_id=current_user.id, target_type="comment", target_id=comment.id).first()

    if existing:
        db.session.delete(existing)
        comment.likes_count = max(0, comment.likes_count - 1)
        liked = False
    else:
        db.session.add(Like(user_id=current_user.id, target_type="comment", target_id=comment.id))
        comment.likes_count += 1
        liked = True

    db.session.commit()
    return jsonify({"liked": liked, "likes_count": comment.likes_count})
