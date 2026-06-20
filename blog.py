from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import current_user, login_required

from extensions import db
from models import BlogPost, Category, Tag, Comment, Like, View, Bookmark, ReadingHistory, User
from utils.helpers import unique_slug, estimate_reading_time, excerpt_from_html, save_uploaded_image

blog_bp = Blueprint("blog", __name__)


# =====================================================================
# Listing — search, category/tag filter, sort, pagination
# =====================================================================
@blog_bp.route("/blog")
def listing():
    page = request.args.get("page", 1, type=int)
    sort = request.args.get("sort", "latest")
    category_slug = request.args.get("category", "")
    tag_slug = request.args.get("tag", "")
    query_text = request.args.get("q", "")

    posts_query = BlogPost.query.filter_by(status="published")

    if query_text:
        posts_query = posts_query.filter(BlogPost.title.ilike(f"%{query_text}%"))

    if category_slug:
        category = Category.query.filter_by(slug=category_slug).first()
        if category:
            posts_query = posts_query.filter(BlogPost.category_id == category.id)

    if tag_slug:
        tag = Tag.query.filter_by(slug=tag_slug).first()
        if tag:
            posts_query = posts_query.filter(BlogPost.tags.contains(tag))

    if sort == "popular":
        posts_query = posts_query.order_by(BlogPost.views_count.desc())
    elif sort == "commented":
        posts_query = posts_query.order_by(BlogPost.comments_count.desc())
    else:
        posts_query = posts_query.order_by(BlogPost.published_at.desc())

    per_page = 9
    pagination = posts_query.paginate(page=page, per_page=per_page, error_out=False)

    categories = Category.query.all()
    tags = Tag.query.limit(20).all()

    return render_template(
        "blog/listing.html",
        pagination=pagination,
        posts=pagination.items,
        categories=categories,
        tags=tags,
        sort=sort,
        category_slug=category_slug,
        tag_slug=tag_slug,
        query_text=query_text,
    )


# =====================================================================
# Single post
# =====================================================================
@blog_bp.route("/blog/<slug>")
def single(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()

    if post.status != "published" and (not current_user.is_authenticated or current_user.id != post.author_id):
        if not (current_user.is_authenticated and current_user.is_admin):
            abort(404)

    # Record a view (one row per visit — also bumps the cached counter)
    view = View(
        post_id=post.id,
        user_id=current_user.id if current_user.is_authenticated else None,
        ip_address=request.remote_addr,
    )
    db.session.add(view)
    post.views_count += 1

    if current_user.is_authenticated:
        history = ReadingHistory(user_id=current_user.id, post_id=post.id)
        db.session.add(history)

    db.session.commit()

    top_comments = (
        Comment.query.filter_by(post_id=post.id, parent_id=None, is_hidden=False)
        .order_by(Comment.created_at.desc())
        .all()
    )

    related_posts = (
        BlogPost.query.filter_by(status="published", category_id=post.category_id)
        .filter(BlogPost.id != post.id)
        .order_by(BlogPost.published_at.desc())
        .limit(3)
        .all()
    )

    return render_template(
        "blog/single.html",
        post=post,
        comments=top_comments,
        related_posts=related_posts,
    )


# =====================================================================
# Create
# =====================================================================
@blog_bp.route("/blog/create", methods=["GET", "POST"])
@login_required
def create():
    categories = Category.query.all()

    if request.method == "POST":
        action = request.form.get("action", "draft")  # 'draft' or 'publish'
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category_id = request.form.get("category_id") or None
        tag_names = [t.strip() for t in request.form.get("tags", "").split(",") if t.strip()]

        if not title:
            flash("Please give your post a title.", "error")
            return render_template("blog/editor.html", categories=categories, post=None, form=request.form)

        if action == "publish" and len(content) < 50:
            flash("Your post needs a bit more content before publishing.", "error")
            return render_template("blog/editor.html", categories=categories, post=None, form=request.form)

        post = BlogPost(
            author_id=current_user.id,
            title=title,
            slug=unique_slug(title, BlogPost),
            content=content,
            excerpt=excerpt_from_html(content),
            category_id=category_id,
            reading_time=estimate_reading_time(content),
            status="published" if action == "publish" else "draft",
            published_at=datetime.utcnow() if action == "publish" else None,
        )

        featured_image = request.files.get("featured_image")
        if featured_image and featured_image.filename:
            try:
                post.featured_image = save_uploaded_image(featured_image, "posts")
            except ValueError as e:
                flash(str(e), "error")
                return render_template("blog/editor.html", categories=categories, post=None, form=request.form)

        post.tags = _resolve_tags(tag_names)

        db.session.add(post)
        db.session.commit()

        flash("Post published!" if action == "publish" else "Draft saved.", "success")
        return redirect(url_for("blog.single", slug=post.slug) if action == "publish" else url_for("dashboard.index"))

    return render_template("blog/editor.html", categories=categories, post=None, form={})


# =====================================================================
# Edit
# =====================================================================
@blog_bp.route("/blog/<slug>/edit", methods=["GET", "POST"])
@login_required
def edit(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    if post.author_id != current_user.id and not current_user.is_admin:
        abort(403)

    categories = Category.query.all()

    if request.method == "POST":
        action = request.form.get("action", "draft")
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category_id = request.form.get("category_id") or None
        tag_names = [t.strip() for t in request.form.get("tags", "").split(",") if t.strip()]

        if not title:
            flash("Please give your post a title.", "error")
            return render_template("blog/editor.html", categories=categories, post=post, form=request.form)

        post.title = title
        if post.slug != unique_slug(title, BlogPost, exclude_id=post.id) and request.form.get("regenerate_slug"):
            post.slug = unique_slug(title, BlogPost, exclude_id=post.id)
        post.content = content
        post.excerpt = excerpt_from_html(content)
        post.category_id = category_id
        post.reading_time = estimate_reading_time(content)
        post.tags = _resolve_tags(tag_names)

        if action == "publish" and post.status != "published":
            post.status = "published"
            post.published_at = datetime.utcnow()
        elif action == "draft":
            post.status = "draft"

        featured_image = request.files.get("featured_image")
        if featured_image and featured_image.filename:
            try:
                post.featured_image = save_uploaded_image(featured_image, "posts")
            except ValueError as e:
                flash(str(e), "error")
                return render_template("blog/editor.html", categories=categories, post=post, form=request.form)

        db.session.commit()
        flash("Post updated.", "success")
        return redirect(url_for("blog.single", slug=post.slug))

    return render_template("blog/editor.html", categories=categories, post=post, form=None)


def _resolve_tags(tag_names):
    """Find-or-create Tag rows for a list of tag name strings."""
    from utils.helpers import slugify
    resolved = []
    for name in tag_names[:8]:
        slug = slugify(name)
        tag = Tag.query.filter_by(slug=slug).first()
        if not tag:
            tag = Tag(name=name, slug=slug)
            db.session.add(tag)
        resolved.append(tag)
    return resolved


# =====================================================================
# Delete
# =====================================================================
@blog_bp.route("/blog/<slug>/delete", methods=["POST"])
@login_required
def delete(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    if post.author_id != current_user.id and not current_user.is_admin:
        abort(403)

    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "info")
    return redirect(url_for("dashboard.index"))


# =====================================================================
# Like / Bookmark (AJAX toggles)
# =====================================================================
@blog_bp.route("/blog/<slug>/like", methods=["POST"])
@login_required
def toggle_like(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    existing = Like.query.filter_by(user_id=current_user.id, target_type="post", target_id=post.id).first()

    if existing:
        db.session.delete(existing)
        post.likes_count = max(0, post.likes_count - 1)
        liked = False
    else:
        db.session.add(Like(user_id=current_user.id, target_type="post", target_id=post.id))
        post.likes_count += 1
        liked = True

    db.session.commit()
    return jsonify({"liked": liked, "likes_count": post.likes_count})


@blog_bp.route("/blog/<slug>/bookmark", methods=["POST"])
@login_required
def toggle_bookmark(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    existing = Bookmark.query.filter_by(user_id=current_user.id, post_id=post.id).first()

    if existing:
        db.session.delete(existing)
        bookmarked = False
    else:
        db.session.add(Bookmark(user_id=current_user.id, post_id=post.id))
        bookmarked = True

    db.session.commit()
    return jsonify({"bookmarked": bookmarked})


# =====================================================================
# Inline image upload for the rich text editor
# =====================================================================
@blog_bp.route("/blog/editor/upload-image", methods=["POST"])
@login_required
def editor_upload_image():
    file = request.files.get("image")
    try:
        url = save_uploaded_image(file, "editor")
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if not url:
        return jsonify({"error": "No file received."}), 400
    return jsonify({"url": url})
