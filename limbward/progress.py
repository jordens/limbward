"""Report current work to the caller, without a web dependency in calculations."""

from contextlib import contextmanager
from contextvars import ContextVar

listener = ContextVar("progress_listener", default=None)


@contextmanager
def station_height(index, total):
    """Keep the station number visible while individual elevation sources change."""
    notify = listener.get()
    if notify is None:
        yield
        return

    def update(status):
        notify(
            {**status, "message": f"Station {index} of {total} · {status['message']}"}
        )

    token = listener.set(update)
    try:
        report("Determining aperture height")
        yield
    finally:
        listener.reset(token)


def report(message, completed=None, total=None, unit=None):
    """Counts describe this stage only. The duration of later stages is unknown."""
    notify = listener.get()
    if notify is not None:
        notify(
            {"message": message, "completed": completed, "total": total, "unit": unit}
        )
