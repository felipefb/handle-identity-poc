"""Job registry used by the minute clock and operator commands."""
from .sync import sync, moves
from .remind import remind
from .dispatch import dispatch
from .crm_push import crm_push
from .summary import summary

JOBS = dict(sync=sync, remind=remind, dispatch=dispatch, crm_push=crm_push, summary=summary)


def scheduled_remind(ctx):
    moves(ctx)
    return remind(ctx)


SCHEDULED = dict(JOBS, remind=scheduled_remind)
