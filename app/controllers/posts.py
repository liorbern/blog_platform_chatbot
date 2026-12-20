from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.forms import PostForm
from app.models import Post

posts_bp = Blueprint("posts", __name__)


def _require_author(post: Post) -> None:
    if post.author_id != current_user.id:
        abort(403)


@posts_bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    pagination = Post.query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=6, error_out=False
    )
    return render_template("posts/index.html", pagination=pagination)


@posts_bp.route("/posts/<int:post_id>")
def detail(post_id: int):
    post = db.get_or_404(Post, post_id)
    return render_template("posts/detail.html", post=post)


@posts_bp.route("/posts/new", methods=["GET", "POST"])
@login_required
def create():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(
            title=form.title.data.strip(),
            content=form.content.data.strip(),
            author_id=current_user.id,
        )
        db.session.add(post)
        db.session.commit()
        flash("Post published!", "success")
        return redirect(url_for("posts.detail", post_id=post.id))

    return render_template("posts/form.html", form=form, heading="New Post")


@posts_bp.route("/posts/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit(post_id: int):
    post = db.get_or_404(Post, post_id)
    _require_author(post)

    form = PostForm(obj=post)
    if form.validate_on_submit():
        post.title = form.title.data.strip()
        post.content = form.content.data.strip()
        db.session.commit()
        flash("Post updated.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))

    return render_template("posts/form.html", form=form, heading="Edit Post")


@posts_bp.route("/posts/<int:post_id>/delete", methods=["POST"])
@login_required
def delete(post_id: int):
    post = db.get_or_404(Post, post_id)
    _require_author(post)

    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "info")
    return redirect(url_for("posts.index"))
