"""统一时间：数据库内一律存「东八区本地时间（无时区）」。"""
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))


def now_local() -> datetime:
    return datetime.now(CST).replace(tzinfo=None)
