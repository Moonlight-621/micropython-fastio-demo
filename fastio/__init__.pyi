def toggle(pin: int, times: int) -> None:
    """Fast GPIO toggle for ``times`` cycles on output pin ``pin``."""


def delay_us(us: int) -> None:
    """Delay for ``us`` microseconds."""


def ultrasonic(trigger_pin: int, echo_pin: int) -> int:
    """Send pulse and return measured distance in millimeters."""


def pwm_start(pin: int, freq: int, duty: int) -> None:
    """Start PWM on ``pin`` with ``freq`` Hz and ``duty`` (0..1023)."""
