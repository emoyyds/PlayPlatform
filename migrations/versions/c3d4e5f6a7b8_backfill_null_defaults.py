"""backfill NULL values for columns that have model defaults

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-11-02

早期迁移用 nullable=True 新增列时没有回填历史行，导致旧数据里
total_spent / total_orders / balance 等字段为 NULL，
直接参与 += 运算就会抛 TypeError（例如老账号充值直接 500）。
这里按模型的默认值把 NULL 统一补上。
"""
from alembic import op
import sqlalchemy as sa


revision = 'c3d4e5f6a7b8'
down_revision = 'b2c3d4e5f6a7'
branch_labels = None
depends_on = None


# 表名 -> [(列名, 默认值), ...]，与 models 里各字段的 default 保持一致
BACKFILL = {
    'users': [
        ('role', 'customer'),
        ('avatar', '/static/img/default_avatar.png'),
        ('is_verified', False),
        ('game_skills', ''),
        ('unit_price', 20),
        ('online_status', 'offline'),
        ('total_orders', 0),
        ('rating', 5.0),
        ('member_level', 'normal'),
        ('total_spent', 0),
        ('team_name', '默认战队'),
        ('status', 'normal'),
    ],
    'wallets': [
        ('balance', 0),
        ('frozen_amount', 0),
        ('total_income', 0),
        ('total_expend', 0),
    ],
    'deposit': [
        ('amount', 0),
        ('level', 'low'),
        ('status', 'inactive'),
    ],
    'orders': [
        ('game', '通用陪玩'),
        ('mode', 'per_round'),
        ('quantity', 1),
        ('unit_price', 0),
        ('total_amount', 0),
        ('tip_amount', 0),
        ('status', 'pending_accept'),
        ('after_sale_status', 'none'),
        ('refund_amount', 0),
    ],
    'recharge_records': [
        ('pay_method', 'balance'),
        ('status', 'success'),
    ],
    'withdraw_records': [
        ('fee', 0),
        ('status', 'pending'),
    ],
    'forum_posts': [
        ('category', 'experience'),
        ('view_count', 0),
        ('reply_count', 0),
        ('is_top', False),
        ('status', 'normal'),
    ],
    'chat_groups': [
        ('group_type', 'order'),
    ],
    'chat_messages': [
        ('msg_type', 'text'),
        ('is_blocked', False),
    ],
}


def upgrade():
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    for table_name, columns in BACKFILL.items():
        if table_name not in existing_tables:
            continue
        present = {c['name'] for c in inspector.get_columns(table_name)}
        for column_name, default in columns:
            if column_name not in present:
                continue
            conn.execute(
                sa.text(
                    'UPDATE "{table}" SET "{column}" = :value '
                    'WHERE "{column}" IS NULL'.format(
                        table=table_name, column=column_name)
                ),
                {'value': default},
            )


def downgrade():
    # 数据回填不可逆，保持原样
    pass
