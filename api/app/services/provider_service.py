from functools import lru_cache

from app.adapters.gmail import GmailAdapter
from app.adapters.gws_cli import GwsCli
from app.core.config import settings


@lru_cache(maxsize=1)
def get_mail_adapter() -> GmailAdapter:
    cli = GwsCli(
        binary=settings.gws_binary,
        account=settings.gws_account,
        timeout_seconds=settings.gws_timeout_seconds,
    )
    return GmailAdapter(cli=cli, user_id=settings.gmail_user_id)
