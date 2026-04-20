def toggle(pin: int, times: int) -> None:
    """Fast GPIO toggle for ``times`` cycles on output pin ``pin``."""


def delay_us(us: int) -> None:
    """Delay for ``us`` microseconds."""


def ultrasonic(trigger_pin: int, echo_pin: int) -> int:
    """Send pulse and return measured distance in millimeters."""


def pwm_start(pin: int, freq: int, duty: int) -> None:
    """Start PWM on ``pin`` with ``freq`` Hz and ``duty`` (0..1023)."""

# class ST7789:
#     def __init__(self, spi, width, height, reset=None, dc=None, cs=None, backlight=None, xstart=0, ystart=0):
#         """Initialize ST7789 display with SPI, width, height, and optional pins."""

#     def fill(self, color: int) -> None:
#         """Fill entire screen with 16-bit RGB565 color."""

#     def pixel(self, x: int, y: int, color: int) -> None:
#         """Draw a single pixel at (x,y) with given color."""
