"""A simulated process crash. It derives from BaseException, like a real interrupt, so the orchestrator's handling of
ordinary errors (a bug in a layer becomes an internal_error failure) cannot catch it: the process just stops."""


class ProcessKilled(BaseException):
    pass
