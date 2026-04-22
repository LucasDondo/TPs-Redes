class Protocol:
    """Base class for application-layer error-recovery protocols.

    Subclasses must define:
    - NAME    (str): human-readable protocol name.
    - ALIASES (set[str]): lower-case strings the user may pass on the command
      line to select this protocol (e.g. ``"stop-and-wait"``, ``"sw"``).
    """

    NAME = ""
    ALIASES: set = set()

    @classmethod
    def from_str(cls, s):
        """Return a protocol instance matching the given string.

        The comparison is case-insensitive.  Raises ``ValueError`` when *s*
        does not match any known protocol.
        """
        s_lower = s.lower()
        for subclass in cls.__subclasses__():
            if hasattr(subclass, "ALIASES") and s_lower in subclass.ALIASES:
                return subclass()
        valid = [
            a
            for sc in cls.__subclasses__()
            if hasattr(sc, "ALIASES")
            for a in sc.ALIASES
        ]
        raise ValueError(
            f"Unknown protocol: '{s}'. Valid options: {valid}"
        )


class StopAndWait(Protocol):
    NAME = "Stop & Wait"
    ALIASES = {"stop-and-wait", "stop_and_wait", "saw", "sw"}


class GoBackN(Protocol):
    NAME = "Go Back N"
    ALIASES = {"go-back-n", "go_back_n", "gbn"}
