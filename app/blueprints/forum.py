from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..models.forum import ForumPost, ForumComment

forum_bp = Blueprint('forum', __name__)

@forum_bp.route('/')
def index():
    """论坛首页"""
    category = request.args.get('category', 'all')
    query = ForumPost.query.filter_by(status='normal')
    
    if category != 'all':
        query = query.filter_by(category=category)
    
    posts = query.order_by(ForumPost.is_top.desc(), ForumPost.create_time.desc()).all()
    
    categories = {
        'all': '全部',
        'experience': '经验交流',
        'skill': '接单技巧',
        'feedback': '问题反馈',
        'notice': '官方公告'
    }
    return render_template('forum/index.html', posts=posts, categories=categories, current_cat=category)

@forum_bp.route('/post/create', methods=['GET', 'POST'])
@login_required
def create_post():
    """发帖"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        category = request.form.get('category', 'experience')
        
        if not title or not content:
            flash('标题和内容不能为空', 'warning')
        else:
            post = ForumPost(
                title=title,
                content=content,
                author_id=current_user.id,
                category=category
            )
            db.session.add(post)
            db.session.commit()
            flash('发帖成功', 'success')
            return redirect(url_for('forum.post_detail', post_id=post.id))
    
    return render_template('forum/create.html')

@forum_bp.route('/post/<int:post_id>', methods=['GET', 'POST'])
def post_detail(post_id):
    """帖子详情"""
    post = ForumPost.query.get_or_404(post_id)
    
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('请先登录', 'warning')
            return redirect(url_for('auth.login'))
        
        content = request.form.get('content', '').strip()
        if content:
            comment = ForumComment(
                post_id=post_id,
                author_id=current_user.id,
                content=content
            )
            post.reply_count += 1
            db.session.add(comment)
            db.session.commit()
            flash('评论成功', 'success')
            return redirect(url_for('forum.post_detail', post_id=post_id))
    
    # 浏览量+1
    post.view_count += 1
    db.session.commit()
    
    comments = ForumComment.query.filter_by(post_id=post_id)\
        .order_by(ForumComment.create_time.asc()).all()
    return render_template('forum/detail.html', post=post, comments=comments)
