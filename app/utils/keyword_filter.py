# 违规关键词库，可自行扩展
BLOCK_WORDS = ['微信', 'vx', 'V信', '扣扣', 'QQ', '手机号', '电话', '加我', '私加', '微']

def filter_keywords(content: str):
    """
    返回：(过滤后内容, 是否拦截)
    """
    blocked = False
    result = content
    for word in BLOCK_WORDS:
        if word in result:
            result = result.replace(word, '*' * len(word))
            blocked = True
    return result, blocked
