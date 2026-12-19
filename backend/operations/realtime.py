import json
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework.utils.encoders import JSONEncoder

logger = logging.getLogger(__name__)


def broadcast(kind, data):
    """Push {kind, data} to every connected dashboard. Never crashes the caller."""
    try:
        safe = json.loads(json.dumps(data, cls=JSONEncoder))
        async_to_sync(get_channel_layer().group_send)(
            "operations", {"type": "broadcast", "payload": {"kind": kind, "data": safe}}
        )
    except Exception:
        logger.exception("Broadcast of %s failed", kind)