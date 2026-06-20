"""
Populates the database with realistic sample data so the platform looks
complete on first run: an admin account, a handful of authors, categories,
tags, published posts (with likes/comments/views), and a couple of drafts.

Run with:  flask --app app seed-db
"""

import random
from datetime import datetime, timedelta

from extensions import db
from models import (
    User, Category, Tag, BlogPost, Comment, Like, View,
    Follow, Bookmark,
)
from utils.helpers import slugify, estimate_reading_time, excerpt_from_html

SAMPLE_CONTENT = """
<p>The best ideas rarely arrive fully formed. They begin as a fragment — a
question, a contradiction, a small observation that refuses to leave you
alone. This is true whether you are designing a product, writing a novel,
or simply trying to understand the world a little better.</p>

<h2>Start with curiosity, not certainty</h2>
<p>Too often we approach a subject already convinced of the conclusion we
want to reach. The more interesting work happens when we let the evidence
surprise us. Curiosity is a discipline as much as a disposition — it asks
us to sit with discomfort a little longer than feels natural.</p>

<blockquote>The cure for boredom is curiosity. There is no cure for
curiosity.</blockquote>

<h2>Build in public, refine in private</h2>
<p>Sharing early drafts invites feedback that no amount of solitary
thinking can replace. But not every idea deserves an audience on day one —
some need quiet incubation before they're ready for scrutiny. Knowing the
difference is its own kind of craft.</p>

<ul>
<li>Write the rough version first, polish later.</li>
<li>Ask one trusted person before asking everyone.</li>
<li>Treat criticism as data, not verdict.</li>
</ul>

<p>None of this guarantees brilliance. But it tilts the odds — and over a
long enough career, tilted odds are the only edge that matters.</p>
"""

CATEGORY_NAMES = ["Technology", "Lifestyle", "Business", "Travel", "Design", "Health", "Culture"]

TAGS = [
    "productivity", "ai", "remote-work", "minimalism", "branding",
    "leadership", "wellness", "photography", "startups", "writing",
]

AUTHORS = [
    {
        "name": "Eleanor Whitfield",
        "username": "eleanorw",
        "email": "eleanor@insighthub.test",
        "bio": "Design lead exploring the intersection of craft, technology, and taste. "
               "Writing about building things that feel inevitable in hindsight.",
        "role": "admin",
    },
    {
        "name": "Marcus Chen",
        "username": "marcuschen",
        "email": "marcus@insighthub.test",
        "bio": "Engineer turned essayist. I write about the quiet decisions behind "
               "good software and the teams that make it.",
        "role": "author",
    },
    {
        "name": "Priya Anand",
        "username": "priyaanand",
        "email": "priya@insighthub.test",
        "bio": "Travel and culture writer with a soft spot for slow mornings and "
               "long train journeys. Based between Bangalore and nowhere in particular.",
        "role": "author",
    },
    {
        "name": "Daniel Ortiz",
        "username": "danielortiz",
        "email": "daniel@insighthub.test",
        "bio": "Health and wellness columnist. Former physiotherapist, current "
               "advocate for evidence over trends.",
        "role": "author",
    },
]

POST_TITLES = [
    "The Quiet Art of Saying No to Good Ideas",
    "Why Your Best Work Happens Off the Clock",
    "Designing for Trust in an Age of Noise",
    "The Hidden Cost of Always Being Available",
    "What Slow Travel Taught Me About Patience",
    "Rebuilding a Career Around Deep Work",
    "The Psychology of a Well-Made Product",
    "Notes on Leading Without a Title",
    "How Minimalism Became a Luxury",
    "The Case for Writing Things Down by Hand",
    "Inside the Studio: A Year of Small Decisions",
    "Why Rest Is a Strategic Advantage",
]


def run_seed():
    db.create_all()

    # --- Categories -----------------------------------------------------
    categories = {}
    for name in CATEGORY_NAMES:
        cat = Category.query.filter_by(name=name).first()
        if not cat:
            cat = Category(name=name, slug=slugify(name), description=f"Stories about {name.lower()}.")
            db.session.add(cat)
        categories[name] = cat
    db.session.commit()

    # --- Tags -------------------------------------------------------------
    tags = {}
    for t in TAGS:
        tag = Tag.query.filter_by(slug=t).first()
        if not tag:
            tag = Tag(name=t.replace("-", " ").title(), slug=t)
            db.session.add(tag)
        tags[t] = tag
    db.session.commit()

    # --- Users -------------------------------------------------------------
    users = []
    for a in AUTHORS:
        user = User.query.filter_by(email=a["email"]).first()
        if not user:
            user = User(
                name=a["name"], username=a["username"], email=a["email"],
                bio=a["bio"], role=a["role"],
                avatar_url=f"https://i.pravatar.cc/200?u={a['username']}",
            )
            user.set_password("password123")
            db.session.add(user)
        users.append(user)
    db.session.commit()

    # --- A reader account for testing comments/likes ------------------------
    reader = User.query.filter_by(email="reader@insighthub.test").first()
    if not reader:
        reader = User(
            name="Jordan Reyes", username="jordanreyes", email="reader@insighthub.test",
            role="reader", bio="Avid reader. Coffee enthusiast.",
            avatar_url="https://i.pravatar.cc/200?u=jordanreyes",
        )
        reader.set_password("password123")
        db.session.add(reader)
    db.session.commit()

    # --- Posts -------------------------------------------------------------
    cat_list = list(categories.values())
    tag_list = list(tags.values())

    for i, title in enumerate(POST_TITLES):
        slug = slugify(title)
        if BlogPost.query.filter_by(slug=slug).first():
            continue

        author = users[i % len(users)]
        category = cat_list[i % len(cat_list)]
        published_days_ago = i * 2 + 1

        post = BlogPost(
            author_id=author.id,
            category_id=category.id,
            title=title,
            slug=slug,
            content=SAMPLE_CONTENT,
            excerpt=excerpt_from_html(SAMPLE_CONTENT),
            featured_image=f"https://picsum.photos/seed/insighthub{i}/1200/700",
            status="published",
            reading_time=estimate_reading_time(SAMPLE_CONTENT),
            published_at=datetime.utcnow() - timedelta(days=published_days_ago),
            views_count=random.randint(120, 4200),
            likes_count=random.randint(8, 340),
        )
        post.tags = random.sample(tag_list, k=3)
        db.session.add(post)
        db.session.flush()

        # A couple of comments per post
        comment1 = Comment(
            post_id=post.id, user_id=reader.id,
            content="This really reframed how I think about this — thank you for writing it.",
        )
        db.session.add(comment1)
        db.session.flush()
        reply = Comment(
            post_id=post.id, user_id=author.id, parent_id=comment1.id,
            content="Really glad it landed well — appreciate you reading!",
        )
        db.session.add(reply)
        post.comments_count = 2

    # One draft per author, for dashboard "Draft Posts" stat
    for author in users:
        draft_title = f"{author.name.split()[0]}'s Untitled Draft"
        slug = slugify(draft_title)
        if not BlogPost.query.filter_by(slug=slug).first():
            db.session.add(BlogPost(
                author_id=author.id,
                title=draft_title,
                slug=slug,
                content="<p>Just getting started on this one…</p>",
                excerpt="Just getting started on this one…",
                status="draft",
                reading_time=1,
            ))

    db.session.commit()

    # --- A follow relationship, for demo profile stats -----------------------
    if not Follow.query.filter_by(follower_id=reader.id, author_id=users[0].id).first():
        db.session.add(Follow(follower_id=reader.id, author_id=users[0].id))
        db.session.commit()

    print(f"Seeded {len(users) + 1} users, {len(categories)} categories, "
          f"{len(tags)} tags, and {BlogPost.query.count()} posts.")
    print("Sample login -> email: eleanor@insighthub.test / password: password123 (admin)")
    print("Sample login -> email: reader@insighthub.test / password: password123 (reader)")


if __name__ == "__main__":
    from app import create_app
    app = create_app()
    with app.app_context():
        run_seed()
