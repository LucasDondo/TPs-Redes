class Protocol:
    NAME = ""

    @classmethod
    def from_str(cls, s):
        for subclass in cls.__subclasses__():
            if s.lower() in subclass.ALIASES:
                return subclass()
        raise ValueError(
            f"Unknown protocol: '{s}'. "
            f"Valid options: {[a for sc in cls.__subclasses__() for a in sc.ALIASES]}"
        )


class StopAndWait(Protocol):
    NAME = "Stop & Wait"
    ALIASES = {"stop-and-wait", "stop_and_wait", "saw", "sw"}


class GoBackN(Protocol):
    NAME = "Go Back N"
    ALIASES = {"go-back-n", "go_back_n", "gbn"}
